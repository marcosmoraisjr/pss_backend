#!/usr/bin/env python3
r"""
.exec_clear_django_migrations.py

Remove TODOS os registros da tabela `django_migrations` usando a API do Django.

- Deve ser executado na raiz do projeto (onde está manage.py).
- Tenta detectar automaticamente DJANGO_SETTINGS_MODULE lendo manage.py.
- NÃO apaga arquivos no disco; somente remove os registros de migração do banco.

USO (PowerShell / CMD):
    # no diretório onde está manage.py
    python .\.exec_clear_django_migrations.py

    # forçar remoção sem prompt (opcional)
    python .\.exec_clear_django_migrations.py --yes

PRECAUÇÕES:
- Faça backup do banco antes (pg_dump) e mantenha o zip com migrações.
- Teste primeiro em ambiente de dev.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path
import argparse

def abort(msg: str, code: int = 1):
    print("ERRO:", msg, file=sys.stderr)
    sys.exit(code)

def detect_manage_py(start: Path) -> Path | None:
    p = start / "manage.py"
    return p if p.exists() else None

def extract_settings_module(manage_py_path: Path) -> str | None:
    txt = manage_py_path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'os\.environ\.setdefault\(\s*[\'"]DJANGO_SETTINGS_MODULE[\'"]\s*,\s*[\'"]([^\'"]+)[\'"]\s*\)', txt)
    if m:
        return m.group(1)
    m2 = re.search(r'os\.environ\[[\'"]DJANGO_SETTINGS_MODULE[\'"]\]\s*=\s*[\'"]([^\'"]+)[\'"]', txt)
    if m2:
        return m2.group(1)
    return None

def clear_migrations_via_django(settings_module: str, assume_yes: bool):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    try:
        import django
        django.setup()
    except Exception as e:
        abort(f"Falha ao inicializar Django: {e}")

    try:
        from django.db.migrations.recorder import MigrationRecorder
        from django.db import transaction
    except Exception as e:
        abort(f"Falha ao importar MigrationRecorder: {e}")

    qs = MigrationRecorder.Migration.objects.all()
    count_before = qs.count()
    if count_before == 0:
        print("Nenhum registro encontrado em django_migrations (já está vazio). Nada a fazer.")
        return

    print(f"Registros encontrados em django_migrations: {count_before}")
    if not assume_yes:
        confirm = input("Deseja remover TODOS esses registros? (s/N): ").strip().lower()
        if confirm not in ("s", "y"):
            print("Abortado pelo usuário.")
            return

    try:
        with transaction.atomic():
            qs.delete()
        print(f"Registros removidos: {count_before}")
    except Exception as e:
        abort(f"Erro ao remover registros de django_migrations: {e}")

def main():
    parser = argparse.ArgumentParser(description="Remove registros da tabela django_migrations via API Django.")
    parser.add_argument("--yes", "-y", action="store_true", help="Executa sem pedir confirmação interativa.")
    args = parser.parse_args()

    cwd = Path.cwd()
    manage_py = detect_manage_py(cwd)
    if not manage_py:
        print("manage.py não encontrado no diretório atual:", cwd)
        print("Certifique-se de executar este script na raiz do projeto (onde está manage.py).")
        # permitir informar o settings manualmente
        settings_val = input("Se deseja prosseguir, informe DJANGO_SETTINGS_MODULE (ex: 'meuprojeto.settings') ou ENTER para abortar: ").strip()
        if not settings_val:
            abort("Abortado - manage.py não encontrado e DJANGO_SETTINGS_MODULE não informado.")
        settings_module = settings_val
    else:
        print("manage.py encontrado em:", manage_py)
        settings_module = extract_settings_module(manage_py)
        if not settings_module:
            print("Aviso: não foi possível detectar DJANGO_SETTINGS_MODULE automaticamente.")
            val = input("Informe DJANGO_SETTINGS_MODULE (ex: 'meuprojeto.settings') ou ENTER para abortar: ").strip()
            if not val:
                abort("Necessário informar DJANGO_SETTINGS_MODULE. Abortando.")
            settings_module = val

    print("Usando DJANGO_SETTINGS_MODULE =", settings_module)
    clear_migrations_via_django(settings_module, assume_yes=args.yes)

if __name__ == "__main__":
    main()
