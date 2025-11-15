#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
script_renomear_projeto.py
Automatiza renomeio de pacote/projeto Django:
 - opcionalmente cria backup zip do diretório atual
 - substitui ocorrências de NOME_ANTIGO -> NOME_NOVO em arquivos de texto
 - tenta renomear a pasta do projeto (se existir)
 - limpa __pycache__ e .pyc
 - mostra resumo

Uso:
    python .exec_rename_project.py
"""

import os
import sys
import re
import shutil
import time
from pathlib import Path

# ===== CONFIGURAÇÃO =====
DEFAULT_OLD = "nome_atigo"
DEFAULT_NEW = "novo_nome_novo"

TEXT_FILE_EXTS = {
    '.py', '.txt', '.md', '.env', '.yml', '.yaml', '.cfg', '.ini',
    '.json', '.xml', '.dockerignore', '.gitignore', '.rst', '.toml'
}
SPECIAL_FILENAMES = {
    'Dockerfile', 'docker-compose.yml', 'docker-compose.yaml', 'manage.py',
    'Procfile', '.env', '.env.example', 'requirements.txt', 'pyproject.toml',
    'Pipfile', 'README.md'
}


def make_backup(root: Path) -> Path:
    ts = time.strftime('%Y%m%d_%H%M%S')
    backup_name = f'rename_backup_{ts}.zip'
    backup_path = root / backup_name
    print(f"[i] Criando backup do diretório '{root}' em: {backup_path}")
    shutil.make_archive(str(backup_path.with_suffix('')), 'zip', root)
    return backup_path


def is_text_file(path: Path) -> bool:
    return path.name in SPECIAL_FILENAMES or path.suffix.lower() in TEXT_FILE_EXTS


def read_text_file(path: Path):
    for enc in ("utf-8", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except Exception:
            continue
    return None


def write_text_file(path: Path, text: str):
    path.write_text(text, encoding='utf-8')


def remove_pycache_and_pyc(root: Path):
    removed = []
    for dirpath, dirnames, filenames in os.walk(root):
        if '__pycache__' in dirnames:
            pc = Path(dirpath) / '__pycache__'
            try:
                shutil.rmtree(pc)
                removed.append(str(pc))
            except Exception as e:
                print(f"[!] Erro ao remover {pc}: {e}")
        for f in filenames:
            if f.endswith('.pyc'):
                fp = Path(dirpath) / f
                try:
                    fp.unlink()
                    removed.append(str(fp))
                except Exception as e:
                    print(f"[!] Não removeu {fp}: {e}")
    return removed


def safe_rename_dir(src: Path, dst: Path):
    if not src.exists():
        return False, f"Pasta origem '{src}' não existe."
    if dst.exists():
        return False, f"Pasta destino '{dst}' já existe — não renomeado."
    try:
        os.rename(src, dst)
        return True, f"Renomeado: {src} -> {dst}"
    except Exception as e:
        return False, f"Erro ao renomear {src} -> {dst}: {e}"


def main():
    root = Path.cwd()
    print(f"[i] Executando em: {root}")

    # Entrada de nomes
    old = input(f"Nome antigo do app/projeto [{DEFAULT_OLD}]: ").strip() or DEFAULT_OLD
    new = input(f"Nome novo desejado [{DEFAULT_NEW}]: ").strip() or DEFAULT_NEW

    # Perguntar se deseja backup
    do_backup = input("\nDeseja criar backup antes de alterar? (s/n): ").strip().lower()
    backup = None

    if do_backup == "s":
        try:
            backup = make_backup(root)
        except Exception as e:
            print(f"[!] Erro ao criar backup: {e}")
            sys.exit(1)
        print(f"[i] Backup criado com sucesso: {backup}\n")
    else:
        print("[i] Backup NÃO será criado.\n")

    # Confirmação final
    print(f"Confirme: renomear '{old}' → '{new}' ?")
    conf = input("Digite 's' para confirmar: ").strip().lower()
    if conf != 's':
        print("[i] Operação cancelada.")
        sys.exit(0)

    # Regex de substituição
    patterns = [
        (re.compile(re.escape(old) + r'\.'), new + '.'),
        (re.compile(r'(["\'])' + re.escape(old) + r'(["\'])'), r'\1' + new + r'\2'),
        (re.compile(r'\b' + re.escape(old) + r'\b'), new),
        (re.compile(re.escape(old) + r'\/'), new + '/'),
    ]

    changed_files = []
    total_replacements = 0

    # Substituições
    for dirpath, _, filenames in os.walk(root):
        for fname in filenames:
            fp = Path(dirpath) / fname

            if backup and fp == backup:
                continue

            if not is_text_file(fp):
                continue

            content = read_text_file(fp)
            if content is None:
                continue

            new_text = content
            changes = 0

            for regex, repl in patterns:
                new_text, n = regex.subn(repl, new_text)
                changes += n

            if changes > 0 and new_text != content:
                write_text_file(fp, new_text)
                changed_files.append((str(fp.relative_to(root)), changes))
                total_replacements += changes
                print(f"[+] {fp}: {changes} substituições")

    # Renomeio da pasta principal
    old_dir = root / old
    new_dir = root / new
    dir_msg = ""
    if old_dir.exists():
        ok, dir_msg = safe_rename_dir(old_dir, new_dir)
        print(f"[i] {dir_msg}")
    else:
        print(f"[i] Pasta '{old}' não encontrada — renomeio ignorado.")

    # Limpa cache
    removed_cache = remove_pycache_and_pyc(root)

    # Resumo final
    print("\n===== RESUMO =====")
    if backup:
        print(f"Backup: {backup}")
    else:
        print("Backup: NÃO foi criado")

    print(f"Arquivos modificados: {len(changed_files)}")
    print(f"Total de substituições: {total_replacements}")
    if dir_msg:
        print(dir_msg)
    if removed_cache:
        print("Caches removidos:")
        for c in removed_cache:
            print(" -", c)

    print("\nPróximos passos:")
    print(" 1) Verifique manage.py, settings.py, wsgi.py e asgi.py.")
    print(" 2) python manage.py check")
    print(" 3) python manage.py runserver")
    print("Se algo der errado, restaure manualmente ou use o backup.")


if __name__ == "__main__":
    main()
