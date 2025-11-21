#!/usr/bin/env python3
r"""
exec_reset_migrations.py

ZERA TODAS AS MIGRAÇÕES DO PROJETO DJANGO (mantém __init__.py)
---------------------------------------------------------------
O script realiza, na ordem:

1) Verifica se está sendo executado na raiz do projeto (procura manage.py).
2) Cria um backup (zip) de todas as pastas "migrations" encontradas (exceto __pycache__).
   Também executa `python manage.py dumpdata django_migrations --indent 2` e
   grava o JSON em backups/ como checkpoint.
3) Remove TODOS os arquivos de migração *.py e *.pyc dentro de cada migrations/,
   **exceto** o arquivo __init__.py (mantido).
4) Executa:
       python manage.py makemigrations
   para gerar novos arquivos `0001_initial.py` (ou equivalente) para cada app.
5) Executa:
       python manage.py migrate --fake-initial
   Isso marca as migrações iniciais como aplicadas sem alterar o esquema quando as
   tabelas já existem; caso o banco esteja vazio, o Django aplicará as migrações
   normalmente (criando as tabelas).
6) Exibe um sumário e instrui o usuário sobre passos seguintes.

USO:
    # modo interativo (recomendado)
    python exec_reset_migrations.py

    # modo não-interativo (sem prompt de confirmação)
    python exec_reset_migrations.py --yes

OBSERVAÇÕES / LIMITAÇÕES
- Recomendado: rode primeiro em ambiente de desenvolvimento.
- O script faz backup dos arquivos de migração (zip) e exporta o conteúdo da
  tabela django_migrations via `dumpdata` (se manage.py e settings estiverem OK).
- Se o seu projeto usar apps cujas migrações estão fora da árvore (submódulos,
  pacotes instalados, links simbólicos etc.), revise manualmente.
- Se você usa controle de versão (git), é recomendável commitar antes.
- Se houver migrações custom (RunPython, operações complexas de schema), revise
  as novas 0001_initial geradas — elas podem não reproduzir customizações feitas
  via migrations anteriores. Neste caso faça ajustes manuais.

TESTE MENTAL RESUMIDO (por que isto funciona)
- Django mantém quais migrações foram aplicadas na tabela `django_migrations`.
- Ao apagar os arquivos de migração e gerar novas (`makemigrations`), teremos
  um conjunto limpo de `0001_initial.py` por app.
- `migrate --fake-initial` faz o Django marcar a migração inicial como aplicada
  **quando as tabelas já existem** — exatamente o que queremos: deixar o sistema
  como se só existisse a migração que criou o banco.

Execute com responsabilidade.
"""
from __future__ import annotations

import os
import sys
import subprocess
import shutil
import zipfile
import datetime
from pathlib import Path
import argparse

# -------------------- Configurações --------------------
# Caminho relativo/absoluto onde está manage.py (por padrão usa o diretório atual)
PROJECT_ROOT = Path(os.getcwd())
MANAGE_PY = PROJECT_ROOT / "manage.py"

# Pasta onde os backups serão escritos
BACKUP_DIR = PROJECT_ROOT / "backups" / "migrations_reset_backups"
# ------------------------------------------------------


def abort(msg: str, code: int = 1):
    print("ERRO:", msg, file=sys.stderr)
    sys.exit(code)


def run_subproc(cmd: list[str], capture: bool = False, check: bool = True) -> subprocess.CompletedProcess:
    """Exec a command; mostra e retorna o CompletedProcess."""
    print(">>", " ".join(shlex_quote(p) for p in cmd))
    return subprocess.run(cmd, capture_output=capture, text=True, check=check)


def shlex_quote(s: str) -> str:
    # Simples quote para exibição
    return "'" + s.replace("'", "'\"'\"'") + "'"


def find_migration_dirs(root: Path) -> list[Path]:
    """Encontra todas as pastas 'migrations' dentro do projeto (recursivo)."""
    mig_dirs = []
    for dirpath, dirnames, filenames in os.walk(root):
        # pular virtualenvs e .git
        if "/.venv/" in dirpath.replace("\\", "/") or "/venv/" in dirpath.replace("\\", "/"):
            continue
        if "/.git/" in dirpath.replace("\\", "/"):
            continue
        if dirpath.endswith(os.sep + "migrations") or dirpath.endswith("/migrations") or os.path.basename(dirpath) == "migrations":
            p = Path(dirpath)
            # garantir __init__.py existe (se não, ainda vamos criar para manter package)
            mig_dirs.append(p)
    # dedupe and sort
    unique = sorted(set(mig_dirs), key=lambda p: str(p))
    return unique


def backup_migration_dirs(mig_dirs: list[Path], backup_dir: Path) -> Path:
    """Compacta todas as pastas migrations encontradas em um zip e também dumpdata django_migrations."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir.mkdir(parents=True, exist_ok=True)
    zip_path = backup_dir / f"migrations_backup_{timestamp}.zip"

    print(f"[1/4] Fazendo backup das pastas de migração em: {zip_path}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for md in mig_dirs:
            for root, dirs, files in os.walk(md):
                # pular __pycache__
                if "__pycache__" in root:
                    continue
                for file in files:
                    file_path = Path(root) / file
                    arcname = f"{md.name}/{file_path.relative_to(md)}"
                    zf.write(file_path, arcname=str(file_path.relative_to(PROJECT_ROOT)))
    # tentar exportar conteúdo da tabela django_migrations (se manage.py existir)
    dump_path = backup_dir / f"django_migrations_dump_{timestamp}.json"
    if MANAGE_PY.exists():
        print(f"[2/4] Exportando conteúdo de django_migrations para: {dump_path}")
        try:
            # usar manage.py dumpdata
            cp = subprocess.run([sys.executable, str(MANAGE_PY), "dumpdata", "django_migrations", "--indent", "2"],
                                capture_output=True, text=True, check=True)
            dump_path.write_text(cp.stdout, encoding="utf-8")
        except subprocess.CalledProcessError as e:
            print("Aviso: falha ao executar 'dumpdata django_migrations'. Continuando. Saída:", e.stderr)
    else:
        print("Aviso: manage.py não encontrado — pulando dumpdata de django_migrations.")

    return zip_path


def remove_migration_files(mig_dirs: list[Path]) -> None:
    """Remove todos os arquivos de migração *.py (exceto __init__.py) e *.pyc; mantém __init__.py."""
    print("[3/4] Removendo arquivos de migração (exceto __init__.py)...")
    for md in mig_dirs:
        if not md.exists():
            continue
        for item in md.iterdir():
            if item.is_dir():
                # remove __pycache__ se existir
                if item.name == "__pycache__":
                    try:
                        shutil.rmtree(item)
                    except Exception as e:
                        print(f"Aviso: falha ao remover {item}: {e}")
                continue
            # keep __init__.py
            if item.name == "__init__.py":
                continue
            # remove files with typical migration patterns: *.py, *.pyc
            if item.suffix in (".py", ".pyc", ".pyo"):
                try:
                    item.unlink()
                    print("  removido:", item)
                except Exception as e:
                    print(f"Aviso: falha ao remover {item}: {e}")


def ensure_init_in_migration_dirs(mig_dirs: list[Path]) -> None:
    """Garante que cada migrations/ tenha um __init__.py (caso tenha sido removido)."""
    for md in mig_dirs:
        md.mkdir(parents=True, exist_ok=True)
        initf = md / "__init__.py"
        if not initf.exists():
            initf.write_text("# init\n", encoding="utf-8")
            print("  criado:", initf)


def run_manage_py_makemigrations() -> None:
    print("[4/4] Executando: python manage.py makemigrations")
    try:
        subprocess.run([sys.executable, str(MANAGE_PY), "makemigrations"], check=True)
    except subprocess.CalledProcessError as e:
        abort(f"'makemigrations' falhou. Saída: {e}")


def run_manage_py_migrate_fake_initial() -> None:
    print("Executando: python manage.py migrate --fake-initial")
    try:
        subprocess.run([sys.executable, str(MANAGE_PY), "migrate", "--fake-initial"], check=True)
    except subprocess.CalledProcessError as e:
        abort(f"'migrate --fake-initial' falhou. Saída: {e}")


def clear_django_migrations_table() -> None:
    """
    Limpa a tabela django_migrations (remove todos os registros).
    Executa 'python manage.py migrate --plan' para verificar? Aqui tentamos truncar via manage.py dbshell
    se disponível; caso contrário, continua e confiar no migrate --fake-initial.
    """
    print("Limpando registros na tabela django_migrations (se possível)...")
    if not MANAGE_PY.exists():
        print("  manage.py não encontrado — pulando limpeza da tabela django_migrations.")
        return
    # tenta usar dbshell para executar SQL
    try:
        # montar comando que executa: DELETE FROM django_migrations;
        sql_cmd = "DELETE FROM django_migrations;"
        # usa manage.py dbshell e manda via stdin
        proc = subprocess.run([sys.executable, str(MANAGE_PY), "dbshell"], input=sql_cmd, text=True, capture_output=True)
        if proc.returncode == 0:
            print("  tabela django_migrations limpa via dbshell.")
            return
        else:
            # alguns dbshells (psql) precisam de um newline e ; etc; ainda assim, tentar alternativa
            print("  dbshell retornou código", proc.returncode, "- saída:", proc.stderr)
    except Exception as e:
        print("  aviso: não foi possível usar manage.py dbshell para limpar django_migrations:", e)

    # última tentativa: usar shell psql diretamente (se disponível) para truncar
    # mas para não exigir credenciais, pulamos e só avisamos o usuário
    print("  não foi possível truncar automaticamente. Você pode executar manualmente:")
    print("     psql <conn> -c \"DELETE FROM django_migrations;\"")
    print("  (ou use 'python manage.py dbshell' e rode: DELETE FROM django_migrations; )")


def main():
    parser = argparse.ArgumentParser(description="Zera migrações do Django (faz backup, remove arquivos, recria 0001_initial e roda migrate --fake-initial).")
    parser.add_argument("--yes", "-y", action="store_true", help="Executa sem pedir confirmação interativa.")
    args = parser.parse_args()

    # checar manage.py
    if not MANAGE_PY.exists():
        print("Aviso: manage.py não encontrado no diretório atual:", PROJECT_ROOT)
        print("Você deve rodar este script na raiz do projeto (onde está manage.py).")
        # ainda podemos procurar manage.py em subpastas? aqui preferimos abortar.
        if not args.yes:
            ans = input("Deseja continuar mesmo assim? (s/N): ").strip().lower()
            if ans not in ("s", "y"):
                abort("Abortado pelo usuário.")
        else:
            print("Continuando sem manage.py (modo --yes).")

    # encontrar migrations dirs
    mig_dirs = find_migration_dirs(PROJECT_ROOT)
    if not mig_dirs:
        print("Nenhuma pasta 'migrations' encontrada. Ainda assim podemos executar makemigrations/migrate.")
    else:
        print("Pastas migrations encontradas:")
        for m in mig_dirs:
            print("  -", m)

    print()
    if not args.yes:
        confirm = input("ATENÇÃO: isto irá apagar arquivos de migração. Continuar? (s/N): ").strip().lower()
        if confirm not in ("s", "y"):
            abort("Abortado pelo usuário.")

    # 1) backup
    try:
        backup_zip = backup_migration_dirs(mig_dirs, BACKUP_DIR)
        print("Backup das migrações criado em:", backup_zip)
    except Exception as e:
        abort(f"Falha ao criar backup das migrações: {e}")

    # 2) limpar tabela django_migrations (tenta)
    clear_django_migrations_table()

    # 3) remover arquivos de migração
    remove_migration_files(mig_dirs)
    ensure_init_in_migration_dirs(mig_dirs)

    # 4) criar novas migrações (0001_initial)
    if MANAGE_PY.exists():
        run_manage_py_makemigrations()
    else:
        print("manage.py não encontrado. Pule 'makemigrations' e gere manualmente os novos 0001_initial.")

    # 5) aplicar migrations marcando iniciais como aplicadas (sem alterar DB quando já existentes)
    if MANAGE_PY.exists():
        run_manage_py_migrate_fake_initial()
    else:
        print("manage.py não encontrado. Pule 'migrate --fake-initial' e aplique manualmente.")

    print("\n=== Concluído ===")
    print("Resumo:")
    print(" - Backups criados em:", BACKUP_DIR)
    print(" - Arquivos de migração antigos foram removidos (exceto __init__.py).")
    if MANAGE_PY.exists():
        print(" - Novas migrações criadas com 'makemigrations' e aplicadas com 'migrate --fake-initial'.")
    else:
        print(" - Lembre-se de executar manualmente 'python manage.py makemigrations' e 'python manage.py migrate --fake-initial'.")

    print("\nRecomendações pós-ação:")
    print(" 1) Verifique os novos arquivos migrations/0001_initial.py criados para cada app.")
    print(" 2) Teste o projeto: python manage.py check ; python manage.py migrate --plan")
    print(" 3) Se estiver usando git: faça commit dos novos arquivos e guarde o backup zip em local seguro.")
    print("\nSe quiser, eu gero agora um script reverso para restaurar os arquivos de migração a partir do zip (undo).")


if __name__ == "__main__":
    main()
