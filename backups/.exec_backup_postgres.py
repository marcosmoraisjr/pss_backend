#!/usr/bin/env python3
# coding: utf-8
"""
exec_backup_postgres.py - versão para depuração com variáveis DB_*

Funcionalidades:
- Bloco de configuração com DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD (variáveis de ambiente)
- --gzip, --out, --schema, --skip-table, --skip-errors
- --list-tables (mostra e sai), --table (dump apenas uma tabela)
- --verbose (logs no console), --log-file (grava log completo)
- fallback COPY -> SELECT com tratamento de bytea, NULL, user-defined types
- logs de erro por tabela (traceback) para facilitar diagnóstico
"""
import os
import sys
import argparse
import datetime
import gzip
import io
import traceback

try:
    import psycopg2
    from psycopg2 import sql
except Exception:
    print("ERRO: psycopg2 não encontrado. Instale com: pip install psycopg2-binary", file=sys.stderr)
    raise

# ---------------- CONFIGURAÇÃO (pode usar variáveis de ambiente) ----------------
DB_HOST = os.environ.get("DB_HOST", "45.236.189.2")
DB_PORT = int(os.environ.get("DB_PORT", "5434"))
DB_NAME = os.environ.get("DB_NAME", "pss_db")
DB_USER = os.environ.get("DB_USER", "pss_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "pss_password_123")
# ------------------------------------------------------------------------------

DB = {
    "host": DB_HOST,
    "port": DB_PORT,
    "dbname": DB_NAME,
    "user": DB_USER,
    "password": DB_PASSWORD,
}

def dbg(msg, verbose=False, logf=None):
    if verbose:
        print(msg)
    if logf:
        try:
            logf.write(f"{datetime.datetime.now().isoformat()} {msg}\n")
            logf.flush()
        except Exception:
            pass

def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'

def open_output(path: str, gzip_mode: bool):
    if gzip_mode:
        return gzip.open(path, "wt", encoding="utf-8", errors="replace", newline="\n")
    else:
        return open(path, "w", encoding="utf-8", errors="replace", newline="\n")

def detect_tables(cur, schema):
    cur.execute(sql.SQL("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = %s
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """), [schema])
    return [r[0] for r in cur.fetchall()]

def get_columns(cur, schema, table):
    cur.execute(sql.SQL("""
        SELECT column_name, data_type, udt_name, character_maximum_length, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema=%s AND table_name=%s
        ORDER BY ordinal_position;
    """), [schema, table])
    return cur.fetchall()

def find_serial_columns(cur, schema):
    cur.execute(sql.SQL("""
        SELECT table_name, column_name
        FROM information_schema.columns
        WHERE table_schema = %s
          AND column_default LIKE 'nextval(%'
    """), [schema])
    found = []
    for table, col in cur.fetchall():
        cur.execute("SELECT pg_get_serial_sequence(%s, %s)", (f'{schema}.{table}', col))
        seq = cur.fetchone()[0]
        if seq:
            found.append((table, col, seq))
    return found

def write_table_schema(target, cur, schema, table):
    cols = get_columns(cur, schema, table)
    target.write(f"\n-- Tabela: {schema}.{table}\n")
    target.write(f"DROP TABLE IF EXISTS {quote_ident(schema)}.{quote_ident(table)} CASCADE;\n")
    target.write(f"CREATE TABLE {quote_ident(schema)}.{quote_ident(table)} (\n")
    col_lines = []
    for col_name, data_type, udt_name, char_max, is_nullable, col_default in cols:
        typ = data_type
        if char_max and data_type in ("character varying", "varchar", "character"):
            typ = f"varchar({char_max})"
        elif data_type == 'USER-DEFINED':
            typ = udt_name
        line = f"  {quote_ident(col_name)} {typ}"
        if is_nullable == 'NO':
            line += " NOT NULL"
        if col_default:
            line += f" DEFAULT {col_default}"
        col_lines.append(line)
    target.write(",\n".join(col_lines) + "\n);\n")

    # Primary key
    cur.execute(sql.SQL("""
        SELECT kcu.column_name
        FROM information_schema.table_constraints tco
        JOIN information_schema.key_column_usage kcu
          ON kcu.constraint_name = tco.constraint_name
         AND kcu.constraint_schema = tco.constraint_schema
        WHERE tco.constraint_type = 'PRIMARY KEY'
          AND kcu.table_schema = %s
          AND kcu.table_name = %s
        ORDER BY kcu.ordinal_position;
    """), [schema, table])
    pkcols = [r[0] for r in cur.fetchall()]
    if pkcols:
        pkcols_quoted = ", ".join(quote_ident(c) for c in pkcols)
        target.write(f"ALTER TABLE {quote_ident(schema)}.{quote_ident(table)} ADD PRIMARY KEY ({pkcols_quoted});\n")

def safe_text_for_csv(value):
    if value is None:
        return ''
    if isinstance(value, (bytes, bytearray)):
        # Representa bytea como \xhex (psql compatible)
        return '\\x' + value.hex()
    s = str(value)
    if any(ch in s for ch in [',', '"', '\n', '\r']):
        s = '"' + s.replace('"', '""') + '"'
    return s

def export_table_data_copy(target, cur, schema, table, verbose=False, logf=None):
    cur.execute(sql.SQL("SELECT * FROM {}.{} LIMIT 0").format(sql.Identifier(schema), sql.Identifier(table)))
    columns = [desc[0] for desc in cur.description]
    if not columns:
        return
    copy_cmd = f"COPY {quote_ident(schema)}.{quote_ident(table)} ({', '.join(quote_ident(c) for c in columns)}) TO STDOUT WITH CSV"
    target.write(f"\n-- Dados: {schema}.{table}\n")
    try:
        dbg(f"    tentando COPY for {schema}.{table}", verbose, logf)
        cur.copy_expert(copy_cmd, target)
        target.write("\\.\n")
    except Exception as e:
        dbg(f"    WARNING: COPY falhou para {schema}.{table}: {e}", verbose, logf)
        dbg("    fallback para SELECT/CSV", verbose, logf)
        cur.execute(sql.SQL("SELECT * FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table)))
        rows = cur.fetchall()
        for row in rows:
            vals = [safe_text_for_csv(v) for v in row]
            target.write(",".join(vals) + "\n")
        target.write("\\.\n")

def write_sequences_setval(target, cur, schema):
    serials = find_serial_columns(cur, schema)
    if not serials:
        return
    target.write("\n-- Ajuste de sequences\n")
    for table, col, seq in serials:
        try:
            cur.execute(sql.SQL("SELECT COALESCE(MAX({col}), 0) FROM {schema}.{table}").format(
                col=sql.Identifier(col),
                schema=sql.Identifier(schema),
                table=sql.Identifier(table)
            ))
            maxv = cur.fetchone()[0] or 0
            target.write(f"SELECT setval('{seq}', {maxv}, true);\n")
        except Exception as e:
            target.write(f"-- NOTE: falha ao ajustar sequence para {schema}.{table}.{col}: {e}\n")

def dump_database(out_path: str, gzip_mode: bool, schema: str, skip_tables:set, skip_errors: bool, single_table: str or None, verbose: bool=False, log_path: str or None=None):
    conn = None
    logf = None
    if log_path:
        logf = open(log_path, "a", encoding="utf-8", errors="replace")
        dbg("=== Iniciando log de backup ===", verbose, logf)
    try:
        dbg(f"Conectando a {DB['host']}:{DB['port']} db={DB['dbname']} user={DB['user']}", verbose, logf)
        conn = psycopg2.connect(**DB)
        cur = conn.cursor()

        tables = detect_tables(cur, schema)
        dbg(f"Tabelas detectadas ({len(tables)}): {tables}", verbose, logf)

        if single_table:
            if single_table not in tables:
                raise RuntimeError(f"Tabela '{single_table}' não encontrada no schema '{schema}'.")
            tables = [single_table]

        dbg(f"Iniciando dump para: {out_path} (gzip={gzip_mode})", verbose, logf)
        with open_output(out_path, gzip_mode) as f:
            f.write("-- Backup gerado via exec_backup_postgres.py (debug)\n")
            f.write(f"-- Data: {datetime.datetime.now().isoformat()}\n\n")
            # Schema
            for table in tables:
                if table in skip_tables:
                    dbg(f"Pulando tabela (skip): {table}", verbose, logf)
                    f.write(f"\n-- SKIPPED TABLE: {schema}.{table}\n")
                    continue
                try:
                    dbg(f"Escrevendo schema de: {schema}.{table}", verbose, logf)
                    write_table_schema(f, cur, schema, table)
                except Exception as e:
                    dbg(f"ERRO ao escrever schema de {schema}.{table}: {e}", verbose, logf)
                    if logf:
                        logf.write("TRACEBACK schema:\n")
                        traceback.print_exc(file=logf)
                    if skip_errors:
                        f.write(f"\n-- ERROR WRITING SCHEMA {schema}.{table}: {e}\n")
                        continue
                    else:
                        raise

            # Dados via COPY/SELECT
            for table in tables:
                if table in skip_tables:
                    continue
                try:
                    dbg(f"Exportando dados de: {schema}.{table}", verbose, logf)
                    export_table_data_copy(f, cur, schema, table, verbose=verbose, logf=logf)
                except Exception as e:
                    dbg(f"ERRO ao exportar dados de {schema}.{table}: {e}", verbose, logf)
                    if logf:
                        logf.write("TRACEBACK export:\n")
                        traceback.print_exc(file=logf)
                    if skip_errors:
                        f.write(f"\n-- ERROR EXPORTING DATA {schema}.{table}: {e}\n")
                        continue
                    else:
                        raise

            # Sequences
            dbg("Ajustando sequences...", verbose, logf)
            try:
                write_sequences_setval(f, cur, schema)
            except Exception as e:
                dbg(f"ERRO ao ajustar sequences: {e}", verbose, logf)
                if logf:
                    logf.write("TRACEBACK sequences:\n")
                    traceback.print_exc(file=logf)
                if not skip_errors:
                    raise

        dbg(f"Backup finalizado: {out_path}", verbose, logf)
    except Exception as e:
        dbg(f"ERRO durante o backup: {e}", True, logf)
        if logf:
            logf.write("TRACEBACK geral:\n")
            traceback.print_exc(file=logf)
            logf.close()
        if os.path.exists(out_path):
            try:
                os.remove(out_path)
            except Exception:
                pass
        raise
    finally:
        if conn:
            conn.close()
        if logf and not logf.closed:
            logf.close()

def list_tables_and_exit(schema):
    try:
        conn = psycopg2.connect(**DB)
        cur = conn.cursor()
        tables = detect_tables(cur, schema)
        print(f"Tabelas no schema '{schema}':")
        for t in tables:
            print(" -", t)
        conn.close()
    except Exception as e:
        print("Falha ao listar tabelas:", e, file=sys.stderr)
        raise
    sys.exit(0)

def main():
    parser = argparse.ArgumentParser(description="Backup PostgreSQL (psycopg2) - debug-friendly")
    parser.add_argument("--gzip", action="store_true", help="Compress output .sql into .sql.gz")
    parser.add_argument("--out", help="Nome do arquivo de saída (opcional). Por padrão: backup_YYYY-MM-DD_HH-MM-SS.sql(.gz)")
    parser.add_argument("--schema", default="public", help="Schema a exportar (padrão: public)")
    parser.add_argument("--skip-table", action="append", default=[], help="Nome de tabela a pular (pode repetir)")
    parser.add_argument("--skip-errors", action="store_true", help="Continuar se houver erros em tabelas individuais")
    parser.add_argument("--list-tables", action="store_true", help="Listar tabelas detectadas e sair")
    parser.add_argument("--table", help="Exportar apenas uma tabela específica (ignora as outras)")
    parser.add_argument("--verbose", action="store_true", help="Mostrar logs verbosos no console")
    parser.add_argument("--log-file", help="Arquivo de log para gravar erros e DEBUG")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(script_dir, exist_ok=True)

    if args.list_tables:
        list_tables_and_exit(args.schema)

    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    default_name = f"backup_{ts}.sql"
    outname = args.out or default_name
    if args.gzip and not outname.endswith(".gz"):
        outname = outname + ".gz"
    outpath = os.path.join(script_dir, outname)

    try:
        dump_database(outpath, gzip_mode=args.gzip, schema=args.schema, skip_tables=set(args.skip_table), skip_errors=args.skip_errors, single_table=args.table, verbose=args.verbose, log_path=args.log_file)
    except Exception:
        print("❌ Backup interrompido com erro. Veja o log (se especificado) ou a saída acima.", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
