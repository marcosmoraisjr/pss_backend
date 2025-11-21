#!/usr/bin/env python3
r"""
exec_backup_postgres.py

================================================================================
BACKUP DO BANCO POSTGRESQL – VIA PYTHON + PSYCOPG2 (SEM DOCKER)
================================================================================

Este script gera um arquivo de backup .sql (ou .sql.gz) diretamente pelo Python,
conectando ao banco PostgreSQL através da biblioteca psycopg2.

O arquivo de backup é sempre criado **no mesmo diretório onde o script está**,
por exemplo:

    django/backups/backup_YYYY-MM-DD_HH-MM-SS.sql

O backup contém:
- Estrutura básica das tabelas (CREATE TABLE)
- Dados exportados via COPY (rápido e eficiente)
- Ajuste das sequences (SELECT setval)

USO:
    cd django/backups
    python .exec_backup_postgres.py             # gera backup .sql
    python .exec_backup_postgres.py --gzip      # gera backup .sql.gz
    python .exec_backup_postgres.py --out nome.sql  # nome customizado

================================================================================
"""

import os
import sys
import argparsecls
import datetime
import gzip
import io

try:
    import psycopg2
    from psycopg2 import sql
except Exception as e:
    print("ERRO: psycopg2 não encontrado. Instale com: pip install psycopg2-binary", file=sys.stderr)
    raise

# ----------------- CONFIGURAÇÃO PADRÃO (pode usar variáveis de ambiente) -----------------
DB = {
    "dbname": os.environ.get("DB_NAME", os.environ.get("PGDATABASE", "pss_db")),
    "user": os.environ.get("DB_USER", os.environ.get("PGUSER", "pss_user")),
    "password": os.environ.get("DB_PASSWORD", os.environ.get("PGPASSWORD", "pss_password_123")),
    "host": os.environ.get("DB_HOST", "45.236.189.2"),
    "port": int(os.environ.get("DB_PORT", "5434")),
}
# ----------------------------------------------------------------------------------------

def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'

def open_output(path: str, gzip_mode: bool):
    if gzip_mode:
        return gzip.open(path, "wt", encoding="utf-8")
    else:
        return open(path, "w", encoding="utf-8")

def detect_tables(cur):
    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)
    return [r[0] for r in cur.fetchall()]

def get_columns(cur, table):
    cur.execute(sql.SQL("""
        SELECT column_name, data_type, character_maximum_length, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema='public' AND table_name=%s
        ORDER BY ordinal_position;
    """), [table])
    return cur.fetchall()

def find_serial_columns(cur):
    cur.execute("""
        SELECT table_name, column_name
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND column_default LIKE 'nextval(%'
    """)
    found = []
    for table, col in cur.fetchall():
        cur.execute("SELECT pg_get_serial_sequence(%s, %s)", (f'public.{table}', col))
        seq = cur.fetchone()[0]
        if seq:
            found.append((table, col, seq))
    return found

def write_table_schema(target, cur, table):
    cols = get_columns(cur, table)
    target.write(f"\n-- Tabela: {table}\n")
    target.write(f"DROP TABLE IF EXISTS {quote_ident(table)} CASCADE;\n")
    target.write(f"CREATE TABLE {quote_ident(table)} (\n")
    col_lines = []
    for col_name, data_type, char_max, is_nullable, col_default in cols:
        typ = data_type
        if char_max and data_type in ("character varying", "varchar", "character"):
            typ = f"varchar({char_max})"
        line = f"  {quote_ident(col_name)} {typ}"
        if is_nullable == 'NO':
            line += " NOT NULL"
        if col_default:
            line += f" DEFAULT {col_default}"
        col_lines.append(line)
    target.write(",\n".join(col_lines) + "\n);\n")

    cur.execute(sql.SQL("""
        SELECT kcu.column_name
        FROM information_schema.table_constraints tco
        JOIN information_schema.key_column_usage kcu
          ON kcu.constraint_name = tco.constraint_name
         AND kcu.constraint_schema = tco.constraint_schema
        WHERE tco.constraint_type = 'PRIMARY KEY'
          AND kcu.table_schema = 'public'
          AND kcu.table_name = %s
        ORDER BY kcu.ordinal_position;
    """), [table])
    pkcols = [r[0] for r in cur.fetchall()]
    if pkcols:
        pkcols_quoted = ", ".join(quote_ident(c) for c in pkcols)
        target.write(f"ALTER TABLE {quote_ident(table)} ADD PRIMARY KEY ({pkcols_quoted});\n")

def export_table_data_copy(target, cur, table):
    cur.execute(sql.SQL("SELECT * FROM {} LIMIT 0").format(sql.Identifier(table)))
    columns = [desc[0] for desc in cur.description]
    if not columns:
        return
    # escreve header COPY ... FROM stdin WITH CSV;
    cols_for_copy = ", ".join(quote_ident(c) for c in columns)
    target.write(f"\n-- Dados: {table}\n")
    # Escrevemos o comando COPY tal como o psql espera para o restore
    # Usaremos o próprio cur.copy_expert("COPY ... TO STDOUT WITH CSV", target)
    # Porém, copy_expert precisa escrever para um file-like binário/text; ele aceita file-like de texto.
    copy_cmd = f"COPY {quote_ident(table)} ({', '.join(columns)}) TO STDOUT WITH CSV"
    try:
        # copia diretamente para o arquivo (target: file-like texto)
        cur.copy_expert(copy_cmd, target)
    except Exception as e:
        # fallback: SELECT e escrever CSV manualmente (menos eficiente)
        print(f"Aviso: COPY para tabela {table} falhou ({e}). Fazendo fallback com SELECT/format manual.")
        cur.execute(sql.SQL("SELECT * FROM {}").format(sql.Identifier(table)))
        rows = cur.fetchall()
        for row in rows:
            vals = []
            for v in row:
                if v is None:
                    vals.append("")
                else:
                    s = str(v).replace('"', '""')
                    if any(ch in s for ch in [',', '"', '\n', '\r']):
                        s = f'"{s}"'
                    vals.append(s)
            target.write(",".join(vals) + "\n")
    # finalizador compatível com psql (quando restaurar via psql, usaria COPY ... FROM stdin; ... \.)
    target.write("\\.\n")

def write_sequences_setval(target, cur):
    serials = find_serial_columns(cur)
    if not serials:
        return
    target.write("\n-- Ajuste de sequences\n")
    for table, col, seq in serials:
        try:
            cur.execute(sql.SQL("SELECT COALESCE(MAX({col}), 0) FROM {table}").format(
                col=sql.Identifier(col),
                table=sql.Identifier(table)
            ))
            maxv = cur.fetchone()[0] or 0
            target.write(f"SELECT setval('{seq}', {maxv}, true);\n")
        except Exception as e:
            target.write(f"-- NOTE: falha ao ajustar sequence para {table}.{col}: {e}\n")

def dump_database(out_path: str, gzip_mode: bool):
    conn = None
    try:
        print(f"🔄 Conectando ao PostgreSQL em {DB['host']}:{DB['port']}...")
        conn = psycopg2.connect(**DB)
        cur = conn.cursor()

        tables = detect_tables(cur)
        print(f"📥 Tabelas detectadas: {len(tables)}")

        print(f"📦 Iniciando dump para: {out_path} (gzip={gzip_mode})")
        with open_output(out_path, gzip_mode) as f:
            f.write("-- Backup gerado via exec_backup_postgres.py\n")
            f.write(f"-- Data: {datetime.datetime.now().isoformat()}\n\n")
            # Schema
            for table in tables:
                print("📐 Escrevendo schema de:", table)
                write_table_schema(f, cur, table)

            # Dados via COPY
            for table in tables:
                print("💾 Exportando dados (COPY) de:", table)
                export_table_data_copy(f, cur, table)

            # Sequences
            print("🔁 Ajustando sequences...")
            write_sequences_setval(f, cur)

        print("✅ Backup finalizado:", out_path)
    except Exception as e:
        print("❌ ERRO durante o backup:", e, file=sys.stderr)
        if os.path.exists(out_path):
            try:
                os.remove(out_path)
            except Exception:
                pass
        raise
    finally:
        if conn:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Backup PostgreSQL (via psycopg2).")
    parser.add_argument("--gzip", action="store_true", help="Compress output .sql into .sql.gz")
    parser.add_argument("--out", help="Nome do arquivo de saída (opcional). Por padrão: backup_YYYY-MM-DD_HH-MM-SS.sql(.gz)")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(script_dir, exist_ok=True)

    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    default_name = f"backup_{ts}.sql"
    outname = args.out or default_name
    if args.gzip and not outname.endswith(".gz"):
        outname = outname + ".gz"
    outpath = os.path.join(script_dir, outname)

    try:
        dump_database(outpath, gzip_mode=args.gzip)
    except Exception:
        print("❌ Backup interrompido com erro.", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
