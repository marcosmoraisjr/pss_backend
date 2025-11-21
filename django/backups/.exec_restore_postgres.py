#!/usr/bin/env python3
"""
.exec_restore_postgres.py

Restaura um backup gerado pelo exec_backup_postgres.py (formato SQL com COPY ... FROM stdin WITH CSV).
Suporta arquivos .sql e .sql.gz.

Prioridade de execução:
 1) Usa o cliente 'psql' se estiver disponível (recomendado).
 2) Caso contrário, faz restore via psycopg2 (parsing básico de SQL + blocos COPY).

USO:
    python .exec_restore_postgres.py --file backup_YYYY-MM-DD_...sql

Configuração (padrão / pode ser substituída por variáveis de ambiente):
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD

Observações:
- Recomenda-se testar em um banco de desenvolvimento antes de restaurar em produção.
- O parser via psycopg2 tenta lidar com:
    * comandos SQL terminados em ';'
    * blocos COPY ... FROM stdin WITH CSV; ... \.  (usa cursor.copy_expert)
"""

import os
import sys
import argparse
import subprocess
import shutil
import gzip
import io
import psycopg2
from psycopg2 import sql

# ---------------- CONFIGURAÇÃO (pode usar variáveis de ambiente) ----------------
DB_HOST = os.environ.get("DB_HOST", "45.236.189.2")
DB_PORT = int(os.environ.get("DB_PORT", "5434"))
DB_NAME = os.environ.get("DB_NAME", "pss_db")
DB_USER = os.environ.get("DB_USER", "pss_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "pss_password_123")
# ------------------------------------------------------------------------------

def has_psql():
    return shutil.which("psql") is not None

def run_psql_restore(file_path: str):
    """
    Usa psql para restaurar. Se for .gz, usa gunzip -c | psql.
    """
    conn_uri = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    if file_path.endswith(".gz"):
        # gunzip -c file.gz | psql "conn"
        gunzip = shutil.which("gunzip") or shutil.which("gzcat")  # prefer gunzip
        if gunzip:
            cmd = f'gunzip -c {shlex_quote(file_path)} | psql {shlex_quote(conn_uri)}'
            print("Executando (pipe):", cmd)
            # Use shell=True to allow pipe
            res = subprocess.run(cmd, shell=True)
            if res.returncode != 0:
                raise RuntimeError(f"psql/gunzip retornou código {res.returncode}")
        else:
            # fallback: decompress in Python and pipe to psql stdin
            with gzip.open(file_path, "rb") as fh:
                p = subprocess.Popen(["psql", conn_uri], stdin=subprocess.PIPE)
                p.stdin.write(fh.read())
                p.stdin.close()
                p.wait()
                if p.returncode != 0:
                    raise RuntimeError(f"psql retornou código {p.returncode}")
    else:
        cmd = ["psql", conn_uri, "-f", file_path]
        print("Executando:", " ".join(cmd))
        res = subprocess.run(cmd)
        if res.returncode != 0:
            raise RuntimeError(f"psql retornou código {res.returncode}")

def shlex_quote(s: str) -> str:
    """Quote helper for shell display."""
    return "'" + s.replace("'", "'\"'\"'") + "'"

# ------------------ RESTORE VIA psycopg2 (fallback) ------------------
def restore_via_psycopg2(file_path: str):
    """
    Lê o arquivo (suporta gzip) e aplica comandos:
      - executa SQL convencionais agrupando por ';'
      - detecta blocos COPY ... FROM stdin WITH CSV; ... \.  e executa via copy_expert
    Limitações: parser simples, mas cobre o formato gerado pelo exec_backup_postgres.py.
    """
    print("Restaurando via psycopg2 (fallback). Isso pode demorar para arquivos grandes.")
    # Abre arquivo (text mode)
    opener = gzip.open if file_path.endswith(".gz") else open
    with opener(file_path, "rt", encoding="utf-8", errors="replace") as fh:
        conn = psycopg2.connect(dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD,
                                host=DB_HOST, port=DB_PORT)
        conn.autocommit = False
        cur = conn.cursor()
        buffer_statements = []  # acumula linhas de statements SQL fora blocos COPY
        in_copy = False
        copy_header = None     # linha COPY ... FROM stdin WITH CSV;
        copy_columns = None    # lista de colunas
        copy_table = None
        copy_data_lines = []

        def flush_statements():
            nonlocal buffer_statements
            if not buffer_statements:
                return
            sql_text = "\n".join(buffer_statements).strip()
            if not sql_text:
                buffer_statements = []
                return
            try:
                # Pode conter múltiplas instruções separadas por ';'
                cur.execute(sql.SQL(sql_text))
            except Exception as e:
                conn.rollback()
                print("Erro executando SQL:", e)
                print("SQL falhou:", sql_text[:1000])
                raise
            buffer_statements = []

        for raw_line in fh:
            line = raw_line.rstrip("\n")
            if not in_copy:
                # Detecta início de bloco COPY gerado pelo backup
                if line.startswith("COPY ") and " FROM stdin" in line:
                    in_copy = True
                    copy_header = line
                    # tenta extrair tabela e colunas (ex: COPY "table" (col1,col2) FROM stdin WITH CSV;)
                    # simplificação: localiza primeiro '(' e ')'
                    try:
                        left_paren = line.index("(")
                        right_paren = line.index(")", left_paren)
                        cols_part = line[left_paren+1:right_paren]
                        copy_columns = [c.strip().strip('"') for c in cols_part.split(",")]
                    except Exception:
                        copy_columns = None
                    # tenta pegar tabela nome entre 'COPY ' e ' ('
                    try:
                        table_part = line[5:left_paren].strip()
                        copy_table = table_part.strip().strip('"')
                    except Exception:
                        copy_table = None
                    # flush pending SQL before COPY
                    flush_statements()
                    copy_data_lines = []
                else:
                    buffer_statements.append(line)
                    # flush if ends with semicolon
                    if line.strip().endswith(";"):
                        # join and execute
                        try:
                            flush_statements()
                        except Exception:
                            cur.close()
                            conn.close()
                            raise
            else:
                # dentro de bloco COPY: ler linhas até encontrar "\."
                if line == r"\.":
                    # execute copy using copy_expert with the COPY ... FROM STDIN WITH CSV command
                    try:
                        # monta comando COPY ... FROM STDIN WITH CSV
                        if copy_columns:
                            cols_quoted = ", ".join([sql.Identifier(c).string for c in copy_columns])
                            # Note: building SQL via strings — safer to use the original copy_header if possible
                            copy_cmd = copy_header  # use original header
                        else:
                            copy_cmd = copy_header
                        # prepara dados como file-like
                        data_stream = io.StringIO("\n".join(copy_data_lines) + "\n")
                        # usa copy_expert para executar
                        cur.copy_expert(copy_cmd.replace(" FROM stdin", " FROM STDIN"), data_stream)
                        conn.commit()
                    except Exception as e:
                        conn.rollback()
                        cur.close()
                        conn.close()
                        print("Erro durante COPY:", e)
                        raise
                    # reset estado
                    in_copy = False
                    copy_header = None
                    copy_columns = None
                    copy_table = None
                    copy_data_lines = []
                else:
                    # acumula linha de dados do COPY
                    copy_data_lines.append(line)

        # Após ler todo o arquivo, flush final
        try:
            flush_statements()
            conn.commit()
        except Exception as e:
            conn.rollback()
            print("Erro final ao executar statements:", e)
            cur.close()
            conn.close()
            raise

        cur.close()
        conn.close()
        print("✅ Restauração via psycopg2 concluída com sucesso.")

def main():
    parser = argparse.ArgumentParser(description="Restaura backup PostgreSQL (suporta .sql e .sql.gz).")
    parser.add_argument("--file", "-f", required=True, help="Caminho para o arquivo de backup (.sql ou .sql.gz)")
    parser.add_argument("--use-psql", action="store_true", help="Força usar psql mesmo que o script suporte fallback")
    args = parser.parse_args()

    file_path = args.file
    if not os.path.exists(file_path):
        print("Arquivo não encontrado:", file_path, file=sys.stderr)
        sys.exit(2)

    # Se psql disponível e não for forçado o fallback, tenta psql
    if has_psql() and not args.use_psql:
        try:
            print("Cliente psql encontrado. Usando psql para restaurar (mais rápido e completo).")
            run_psql_restore(file_path)
            print("✅ Restauração via psql concluída.")
            return
        except Exception as e:
            print("Falha ao restaurar via psql:", e)
            print("Tentando fallback via psycopg2...")

    # fallback via psycopg2
    try:
        restore_via_psycopg2(file_path)
    except Exception as e:
        print("ERRO: restauração falhou:", e, file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    import argparse
    main()
