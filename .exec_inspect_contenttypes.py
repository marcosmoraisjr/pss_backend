#!/usr/bin/env python3
r"""
.exec_inspect_contenttypes.py

Inspeciona a tabela `django_content_type` e (opcionalmente) adiciona a coluna `name`
se estiver faltando. Feito para Windows PowerShell (evita problemas de escaping).

USO:
    # Apenas inspeciona:
    python .\.exec_inspect_contenttypes.py

    # Inspeciona e adiciona a coluna 'name' se não existir (com confirmação):
    python .\.exec_inspect_contenttypes.py --add-name

    # Idem, sem prompt de confirmação:
    python .\.exec_inspect_contenttypes.py --add-name --yes

Observações:
- Rode na raiz do projeto (onde está manage.py) com o venv ativado.
- O script faz backup CSV da tabela antes de alterar (dir: backups/contenttypes_backup_...).
"""
from __future__ import annotations

import os
import sys
import argparse
import csv
import datetime
from pathlib import Path

def abort(msg: str, code: int = 1):
    print("ERRO:", msg, file=sys.stderr)
    sys.exit(code)

def detect_manage_py(start: Path) -> Path | None:
    p = start / "manage.py"
    return p if p.exists() else None

def setup_django(manage_py_path: Path):
    # tenta extrair DJANGO_SETTINGS_MODULE do manage.py (fallback pedir ao usuário)
    txt = manage_py_path.read_text(encoding="utf-8", errors="ignore")
    import re
    m = re.search(r'os\.environ\.setdefault\(\s*[\'"]DJANGO_SETTINGS_MODULE[\'"]\s*,\s*[\'"]([^\'"]+)[\'"]\s*\)', txt)
    if m:
        settings_module = m.group(1)
    else:
        # pedir ao usuário
        print("Aviso: não foi possível extrair DJANGO_SETTINGS_MODULE automaticamente de manage.py.")
        settings_module = input("Informe DJANGO_SETTINGS_MODULE (ex: 'app.settings') ou ENTER para abortar: ").strip()
        if not settings_module:
            abort("DJANGO_SETTINGS_MODULE não informado. Abortando.")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    try:
        import django
        django.setup()
    except Exception as e:
        abort(f"Falha ao inicializar Django: {e}")

def inspect_contenttypes():
    from django.db import connection
    cur = connection.cursor()
    cur.execute("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'django_content_type'
        ORDER BY ordinal_position
    """)
    cols = cur.fetchall()
    # também contar linhas
    cur.execute("SELECT COUNT(*) FROM django_content_type")
    count = cur.fetchone()[0]
    return cols, count

def backup_contenttypes_csv(backup_dir: Path):
    from django.db import connection
    cur = connection.cursor()
    cur.execute("SELECT * FROM django_content_type")
    rows = cur.fetchall()
    columns = [d[0] for d in cur.description]
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir.mkdir(parents=True, exist_ok=True)
    csv_path = backup_dir / f"django_content_type_backup_{timestamp}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        for r in rows:
            writer.writerow(r)
    return csv_path, len(rows)

def add_name_column_and_populate():
    from django.db import connection
    cur = connection.cursor()
    # 1) add column if not exists
    cur.execute("ALTER TABLE django_content_type ADD COLUMN IF NOT EXISTS name varchar(255);")
    # 2) populate with initcap(model) for rows where name is NULL or empty
    # initcap is supported by Postgres; if not, fallback to simple capitalise in Python
    try:
        cur.execute("UPDATE django_content_type SET name = initcap(model) WHERE name IS NULL OR trim(name) = '';")
    except Exception:
        # fallback: fetch rows and update per-row in Python
        cur.execute("SELECT id, model FROM django_content_type WHERE name IS NULL OR trim(name) = '';")
        rows = cur.fetchall()
        for rid, model in rows:
            val = model.capitalize() if isinstance(model, str) else str(model)
            cur.execute("UPDATE django_content_type SET name = %s WHERE id = %s;", [val, rid])
    # commit
    connection = cur.connection
    connection.commit()

def main():
    parser = argparse.ArgumentParser(description="Inspeciona / corrige django_content_type (adiciona coluna 'name' se necessário).")
    parser.add_argument("--add-name", action="store_true", help="Adicionar a coluna 'name' se não existir (com backup).")
    parser.add_argument("--yes", "-y", action="store_true", help="Executa sem pedir confirmação para alterações.")
    args = parser.parse_args()

    cwd = Path.cwd()
    manage_py = detect_manage_py(cwd)
    if not manage_py:
        abort("manage.py não encontrado no diretório atual. Rode este script na raiz do projeto (onde está manage.py).")

    setup_django(manage_py)

    cols, count = inspect_contenttypes()
    print("Colunas da tabela django_content_type:")
    for c in cols:
        print(f"  - {c[0]} ({c[1]}) nullable={c[2]}")
    print("Total de linhas:", count)

    col_names = [c[0] for c in cols]
    if "name" in col_names:
        print("A coluna 'name' já existe — nada a fazer.")
        return

    if not args.add_name:
        print("\nA coluna 'name' NÃO existe. Se quiser que eu a adicione (com backup), execute com:")
        print("    python .\\.exec_inspect_contenttypes.py --add-name")
        print("Ou para executar sem confirmação:")
        print("    python .\\.exec_inspect_contenttypes.py --add-name --yes")
        return

    # add-name flow
    backup_dir = cwd / "backups" / "contenttypes_backups"
    print("\nA coluna 'name' NÃO existe. O script fará:")
    print("  1) criar backup CSV da tabela em:", backup_dir)
    print("  2) adicionar a coluna 'name' (varchar(255))")
    print("  3) popular 'name' com initcap(model) para linhas vazias")
    if not args.yes:
        ok = input("Continuar? (s/N): ").strip().lower()
        if ok not in ("s", "y"):
            print("Abortado pelo usuário.")
            return

    print("Criando backup CSV...")
    csv_path, rows = backup_contenttypes_csv(backup_dir)
    print(f"Backup criado: {csv_path} (linhas: {rows})")

    print("Aplicando alteração: adicionando coluna 'name' e populando...")
    try:
        add_name_column_and_populate()
    except Exception as e:
        print("Erro ao aplicar alteração:", e, file=sys.stderr)
        print("Verifique o backup CSV e corrija manualmente se necessário.")
        return

    print("Alteração aplicada com sucesso. Verifique executando novamente sem --add-name.")
    cols_after, count_after = inspect_contenttypes()
    print("Colunas agora:")
    for c in cols_after:
        print(f"  - {c[0]} ({c[1]}) nullable={c[2]}")
    print("Total de linhas:", count_after)
    print("\nPróximo passo sugerido: rode `python manage.py migrate` novamente para continuar as migrations.")

if __name__ == "__main__":
    main()
