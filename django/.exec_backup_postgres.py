"""
===========================================================
SCRIPT DE BACKUP DO BANCO POSTGRESQL USANDO DOCKER (pg_dump)
===========================================================

Como gerar o backup:
--------------------
1. Abra o terminal na raiz do projeto (VS Code, CMD ou PowerShell).
2. Execute:
       python .exec_backup_postgres.py
3. O arquivo será criado na pasta:
       backups/backup_YYYY-MM-DD_HH-mm-ss.sql


Como restaurar o backup usando Docker:
--------------------------------------

1. Entre no psql dentro do Docker:
       docker run -it --rm postgres:16 \
           psql "postgresql://USUARIO:SENHA@HOST:PORTA/NOME_DO_BANCO"

2. (Opcional) Crie um novo banco para restaurar:
       CREATE DATABASE pss_db_restore;

3. Saia do psql:
       \q

4. Execute o comando de restauração:
       docker run -it --rm -v "CAMINHO_DO_BACKUP:/restore" postgres:16 \
           psql "postgresql://USUARIO:SENHA@HOST:PORTA/NOME_DO_BANCO" \
           -f /restore/NOME_DO_ARQUIVO.sql

Exemplo real:
    docker run -it --rm -v "D:/Dev/projeto_pss/pss_backend/backups:/restore" postgres:16 \
        psql "postgresql://pss_user:pss_password_123@45.236.189.2:5434/pss_db_restore" \
        -f /restore/backup_2025-11-15_08-48-43.sql

===========================================================
"""

import subprocess
import datetime
import os
import sys

# ========= CONFIGURAÇÕES DO SEU BANCO =========
DB_HOST = "45.236.189.2"
DB_PORT = "5434"
DB_NAME = "pss_db"
DB_USER = "pss_user"
DB_PASSWORD = "pss_password_123"

# ========= PASTA DE BACKUP =========
BACKUP_DIR = "backups"
os.makedirs(BACKUP_DIR, exist_ok=True)

# ========= FORMATO DO NOME DO ARQUIVO =========
timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
backup_filename = f"backup_{timestamp}.sql"
backup_path = os.path.join(BACKUP_DIR, backup_filename)

# ========= URL DE CONEXÃO =========
DATABASE_URL = (
    f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# ========= COMANDO DOCKER pg_dump (PostgreSQL 16) =========
command = [
    "docker",
    "run",
    "--rm",
    "-v", f"{os.path.abspath(BACKUP_DIR)}:/backup",
    "postgres:16",
    "pg_dump",
    DATABASE_URL,
    "-F", "p",  # formato SQL plain
    "-f", f"/backup/{backup_filename}",
]

print("\n=====================================================")
print("📀 INICIANDO BACKUP DO BANCO DE DADOS")
print("=====================================================")
print(f"📁 Arquivo alvo: {backup_path}")
print("🔧 Executando Docker...\n")

try:
    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode == 0:
        print("✅ BACKUP GERADO COM SUCESSO!")
        print(f"📌 Local do arquivo:\n   {backup_path}")
    else:
        print("❌ ERRO AO EXECUTAR pg_dump:")
        print(result.stderr)
        sys.exit(1)

except Exception as e:
    print("❌ ERRO AO EXECUTAR O DOCKER:")
    print(str(e))
    sys.exit(1)

print("\n=====================================================")
print("🎉 Processo concluído.")
print("=====================================================\n")
