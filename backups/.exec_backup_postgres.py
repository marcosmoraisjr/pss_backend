#!/usr/bin/env python3
# coding: utf-8
"""
exec_backup_postgres.py - Backup PostgreSQL robusto (psycopg2)
Versão corrigida e melhorada por Marcos (refatorado).

Principais melhorias:
- Gera CREATE SEQUENCE com parâmetros e ALTER SEQUENCE ... OWNED BY
- Recria constraints (PK, FK, UNIQUE, CHECK) após os COPY dos dados
- Recria índices (pg_indexes)
- Exporta ENUM types
- Emite OWNERs (tabelas/sequences)
- Usa arquivo .tmp e rename no final (evita arquivos truncados)
- Mensagens em português e log opcional
- Fallback COPY -> SELECT/CSV caso COPY TO STDOUT falhe
- Usa autocommit no connection
"""
from __future__ import annotations
import os
import sys
import argparse
import datetime
import gzip
import traceback
import re
import tempfile
from typing import List, Tuple, Optional, Set

try:
    import psycopg2
    from psycopg2 import sql
except Exception:
    print("ERRO: psycopg2 não encontrado. Instale com: pip install psycopg2-binary", file=sys.stderr)
    raise

# ---------------- CONFIGURAÇÃO (variáveis de ambiente padrão) ----------------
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

def dbg(msg: str, verbose: bool=False, logf=None):
    txt = f"{datetime.datetime.now().isoformat()} {msg}"
    if verbose:
        print(txt)
    if logf:
        try:
            logf.write(txt + "\n")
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

# ---------- consultas utilitárias ao catálogo para maior fidelidade ----------
def detect_tables(cur, schema: str) -> List[str]:
    cur.execute(sql.SQL("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = %s
          AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """), [schema])
    return [r[0] for r in cur.fetchall()]

def get_columns(cur, schema: str, table: str) -> List[Tuple]:
    # usa format_type no catálogo para obter tipos exatos
    cur.execute(sql.SQL("""
        SELECT a.attname::text,
               format_type(a.atttypid, a.atttypmod) AS coltype,
               NOT a.attnotnull AS is_nullable_flag,
               pg_get_expr(ad.adbin, ad.adrelid) as column_default
        FROM pg_attribute a
        JOIN pg_class c ON a.attrelid = c.oid
        JOIN pg_namespace n ON c.relnamespace = n.oid
        LEFT JOIN pg_attrdef ad ON a.attrelid = ad.adrelid AND a.attnum = ad.adnum
        WHERE n.nspname = %s AND c.relname = %s AND a.attnum > 0 AND NOT a.attisdropped
        ORDER BY a.attnum;
    """), (schema, table))
    rows = cur.fetchall()
    # retorna (column_name, coltype, is_nullable ('YES'/'NO'), column_default)
    return [(r[0], r[1], 'YES' if r[2] else 'NO', r[3]) for r in rows]

def list_enum_types(cur, schema: str) -> List[Tuple[str, List[str]]]:
    cur.execute("""
        SELECT n.nspname::text AS schema_name,
               t.typname::text AS type_name,
               array_agg(e.enumlabel ORDER BY e.enumsortorder) AS labels
        FROM pg_type t
        JOIN pg_enum e ON t.oid = e.enumtypid
        JOIN pg_namespace n ON n.oid = t.typnamespace
        WHERE n.nspname = %s
        GROUP BY n.nspname, t.typname;
    """, (schema,))
    return [(r[1], list(r[2])) for r in cur.fetchall()]

def dump_enum_types(target, cur, schema: str):
    enums = list_enum_types(cur, schema)
    if not enums:
        return
    target.write("\n-- ENUM types\n")
    for name, labels in enums:
        qname = f"{quote_ident(schema)}.{quote_ident(name)}"
        # Criar enum apenas se não existir
        target.write(f"DO $$ BEGIN\n")
        target.write(f"  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = {sql.Literal(name).as_string(cur)}) THEN\n")
        # escrever CREATE TYPE
        vals = ", ".join(sql.Literal(l).as_string(cur) for l in labels)
        target.write(f"    CREATE TYPE {qname} AS ENUM ({vals});\n")
        target.write("  END IF;\nEND$$;\n")

def dump_table_schema(target, cur, schema: str, table: str):
    cols = get_columns(cur, schema, table)
    target.write(f"\n-- Tabela: {schema}.{table}\n")
    target.write(f"DROP TABLE IF EXISTS {quote_ident(schema)}.{quote_ident(table)} CASCADE;\n")
    target.write(f"CREATE TABLE {quote_ident(schema)}.{quote_ident(table)} (\n")
    col_lines = []
    for col_name, col_type, is_nullable, col_default in cols:
        line = f"  {quote_ident(col_name)} {col_type}"
        if is_nullable == 'NO':
            line += " NOT NULL"
        if col_default:
            # col_default pode vir com tipo explícito; escreve como está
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
        return '\\x' + value.hex()
    s = str(value)
    if any(ch in s for ch in [',', '"', '\n', '\r']):
        s = '"' + s.replace('"', '""') + '"'
    return s

def export_table_data_copy(target, cur, schema: str, table: str, verbose: bool=False, logf=None):
    try:
        cur.execute(sql.SQL("SELECT * FROM {}.{} LIMIT 0").format(sql.Identifier(schema), sql.Identifier(table)))
        columns = [desc[0] for desc in cur.description] if cur.description else []
    except Exception as e:
        raise RuntimeError(f"Falha ao obter colunas de {schema}.{table}: {e}")

    if not columns:
        return

    copy_cmd = f"COPY {quote_ident(schema)}.{quote_ident(table)} ({', '.join(quote_ident(c) for c in columns)}) TO STDOUT WITH CSV"
    target.write(f"\n-- Dados: {schema}.{table}\n")
    target.write(f"COPY {quote_ident(schema)}.{quote_ident(table)} ({', '.join(quote_ident(c) for c in columns)}) FROM stdin WITH CSV;\n")
    try:
        dbg(f"  tentando COPY for {schema}.{table}", verbose, logf)
        # copy_expert direciona o COPY TO STDOUT para o nosso stream
        cur.copy_expert(copy_cmd, target)
        target.write("\\.\n")
    except Exception as e:
        dbg(f"  AVISO: COPY falhou para {schema}.{table}: {e}", verbose, logf)
        dbg("  fallback para SELECT/CSV", verbose, logf)
        try:
            cur.execute(sql.SQL("SELECT * FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table)))
            rows = cur.fetchall()
            for row in rows:
                vals = [safe_text_for_csv(v) for v in row]
                target.write(",".join(vals) + "\n")
            target.write("\\.\n")
        except Exception as ex:
            dbg(f"  ERRO no fallback SELECT para {schema}.{table}: {ex}", verbose, logf)
            raise

# ---------- Sequences: recuperar parâmetros e gerar CREATE SEQUENCE ----------
def list_sequences(cur, schema: str) -> List[Tuple]:
    cur.execute("""
        SELECT n.nspname::text AS seq_schema,
               c.relname::text AS seq_name,
               s.seqstart, s.seqincrement, s.seqmin, s.seqmax, s.seqcycle,
               pg_get_userbyid(c.relowner) as owner
        FROM pg_class c
        JOIN pg_namespace n ON c.relnamespace = n.oid
        JOIN pg_sequence s ON s.seqrelid = c.oid
        WHERE n.nspname = %s AND c.relkind = 'S';
    """, (schema,))
    return cur.fetchall()

def dump_sequences_create(target, cur, schema: str):
    seqs = list_sequences(cur, schema)
    if not seqs:
        return
    target.write("\n-- Sequences (criar)\n")
    for seq_schema, seq_name, start, inc, smin, smax, cycle, owner in seqs:
        qname = f"{quote_ident(seq_schema)}.{quote_ident(seq_name)}"
        line = f"CREATE SEQUENCE IF NOT EXISTS {qname} START {start} INCREMENT {inc}"
        if smin is not None:
            line += f" MINVALUE {smin}"
        if smax is not None and smax != -1:
            line += f" MAXVALUE {smax}"
        if cycle:
            line += " CYCLE"
        line += ";\n"
        target.write(line)
        if owner:
            target.write(f"ALTER SEQUENCE {qname} OWNER TO {owner};\n")

# ---------- Ajuste de sequences (setval) buscando colunas serial vinculadas ----------
def find_serial_columns(cur, schema: str) -> List[Tuple[str,str,str]]:
    found = []
    # consulta information_schema para colunas cujo default usa nextval
    cur.execute("""
        SELECT table_name, column_name, column_default
        FROM information_schema.columns
        WHERE table_schema = %s AND column_default LIKE 'nextval(%' 
        ORDER BY table_name, ordinal_position;
    """, (schema,))
    for table, col, col_default in cur.fetchall():
        seq = None
        if col_default:
            m = re.search(r"nextval\('([^']+)'::regclass\)", col_default)
            if m:
                seq = m.group(1)
        if not seq:
            # fallback: pg_get_serial_sequence pode ajudar
            try:
                cur.execute("SELECT pg_get_serial_sequence(%s, %s)", (f"{schema}.{table}", col))
                r = cur.fetchone()
                if r and r[0]:
                    seq = r[0]
            except Exception:
                seq = None
        if seq:
            found.append((table, col, seq))
    return found

def write_sequences_setval(target, cur, schema: str, logf=None):
    try:
        serials = find_serial_columns(cur, schema)
    except Exception as e:
        if logf:
            logf.write(f"{datetime.datetime.now().isoformat()} NOTE: Falha ao detectar serials: {e}\n")
        target.write(f"-- NOTE: Falha ao detectar serials: {e}\n")
        return

    if not serials:
        if logf:
            logf.write(f"{datetime.datetime.now().isoformat()} NOTE: Nenhuma sequence detectada no schema {schema}\n")
        return

    target.write("\n-- Ajuste de sequences (setval)\n")
    for table, col, seq in serials:
        try:
            q = sql.SQL("SELECT COALESCE(MAX({col}), 0) FROM {schema}.{table}").format(
                col=sql.Identifier(col),
                schema=sql.Identifier(schema),
                table=sql.Identifier(table)
            )
            cur.execute(q)
            maxv_result = cur.fetchone()
            maxv = 0
            if maxv_result and len(maxv_result) > 0:
                mv = maxv_result[0]
                try:
                    maxv = int(mv) if mv is not None else 0
                except Exception:
                    maxv = 0
            safe_seq = str(seq).replace("'", "''")
            # Emite setval garantindo que a sequence exista (usuário pode ter criado via dump_sequences_create)
            target.write(f"SELECT setval('{safe_seq}', {maxv}, true);\n")
        except Exception as e:
            target.write(f"-- NOTE: falha ao ajustar sequence para {schema}.{table}.{col}: {e}\n")
            if logf:
                logf.write(f"{datetime.datetime.now().isoformat()} NOTE: falha ao ajustar sequence para {schema}.{table}.{col}: {e}\n")
            continue

# ---------- Constraints (fk, unique, check) e indices ----------

def dump_constraints_after_data(target, cur, schema: str):
    # coletar constraints (exceto PK que já foi gerada)
    cur.execute("""
        SELECT t.relname::text AS table_name,
               con.conname::text AS constraint_name,
               pg_get_constraintdef(con.oid) AS condef,
               con.contype
        FROM pg_constraint con
        JOIN pg_class t ON con.conrelid = t.oid
        JOIN pg_namespace n ON t.relnamespace = n.oid
        WHERE n.nspname = %s
          AND con.contype IN ('f','u','c') -- f: FK, u: unique, c: check
        ORDER BY t.relname;
    """, (schema,))
    rows = cur.fetchall()
    if not rows:
        return
    target.write("\n-- Constraints (FK, UNIQUE, CHECK) - adicionadas pós-dados\n")
    for table_name, conname, condef, contype in rows:
        # se for FK talvez incluir NOT VALID ou validar após import; aqui adicionamos normalmente
        target.write(f"ALTER TABLE {quote_ident(schema)}.{quote_ident(table_name)} ADD CONSTRAINT {quote_ident(conname)} {condef};\n")

def dump_indexes(target, cur, schema: str):
    cur.execute("""
        SELECT indexname, indexdef
        FROM pg_indexes
        WHERE schemaname = %s
        ORDER BY tablename, indexname;
    """, (schema,))
    rows = cur.fetchall()
    if not rows:
        return
    target.write("\n-- Indexes\n")
    for indexname, indexdef in rows:
        # pg_indexes.indexdef já contém o CREATE INDEX completo
        target.write(indexdef + ";\n")

# ---------- Owners (tabelas) ----------
def dump_owners(target, cur, schema: str):
    cur.execute("""
        SELECT c.relname::text as table_name, pg_get_userbyid(c.relowner) as owner
        FROM pg_class c
        JOIN pg_namespace n ON c.relnamespace = n.oid
        WHERE n.nspname = %s AND c.relkind = 'r';
    """, (schema,))
    rows = cur.fetchall()
    if not rows:
        return
    target.write("\n-- Owners (tabelas)\n")
    for table_name, owner in rows:
        if owner:
            target.write(f"ALTER TABLE {quote_ident(schema)}.{quote_ident(table_name)} OWNER TO {owner};\n")

# ---------- Dump principal ----------
def dump_database(out_path: str, gzip_mode: bool, schema: str, skip_tables:Set[str], skip_errors: bool, single_table: Optional[str], verbose: bool=False, log_path: Optional[str]=None):
    conn = None
    logf = None
    tmp_out = out_path + ".tmp"
    if log_path:
        logf = open(log_path, "a", encoding="utf-8", errors="replace")
        dbg("=== Iniciando log de backup ===", verbose, logf)
    try:
        dbg(f"Conectando a {DB['host']}:{DB['port']} db={DB['dbname']} user={DB['user']}", verbose, logf)
        conn = psycopg2.connect(**DB)
        conn.autocommit = True
        cur = conn.cursor()

        tables = detect_tables(cur, schema)
        dbg(f"Tabelas detectadas ({len(tables)}): {tables}", verbose, logf)

        if single_table:
            if single_table not in tables:
                raise RuntimeError(f"Tabela '{single_table}' não encontrada no schema '{schema}'.")
            tables = [single_table]

        dbg(f"Iniciando dump temporário para: {tmp_out} (gzip={gzip_mode})", verbose, logf)
        with open_output(tmp_out, gzip_mode) as f:
            f.write("-- Backup gerado via exec_backup_postgres.py (corrigido)\n")
            f.write(f"-- Data: {datetime.datetime.now().isoformat()}\n\n")

            # Desabilita triggers/refs temporariamente durante restore
            f.write("SET session_replication_role = 'replica';\n\n")

            # ENUM types (antes das tabelas que possam referenciá-los)
            dbg("Exportando types ENUM...", verbose, logf)
            dump_enum_types(f, cur, schema)

            # SEQUENCES: criar com parâmetros (antes do setval, para que existam)
            dbg("Exportando sequences (CREATE)...", verbose, logf)
            dump_sequences_create(f, cur, schema)

            # Schema das tabelas (CREATE TABLE + PK)
            for table in tables:
                if table in skip_tables:
                    dbg(f"Pulando tabela (skip): {table}", verbose, logf)
                    f.write(f"\n-- SKIPPED TABLE: {schema}.{table}\n")
                    continue
                try:
                    dbg(f"Escrevendo schema de: {schema}.{table}", verbose, logf)
                    dump_table_schema(f, cur, schema, table)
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

            # Ajustar sequences (setval) após dados
            dbg("Ajustando sequences (setval)...", verbose, logf)
            write_sequences_setval(f, cur, schema, logf=logf)

            # Constraints (FK, UNIQUE, CHECK) - criá-las após os dados
            dbg("Exportando constraints (FK/UNIQUE/CHECK)...", verbose, logf)
            dump_constraints_after_data(f, cur, schema)

            # Indexes (após constraints/dados)
            dbg("Exportando índices...", verbose, logf)
            dump_indexes(f, cur, schema)

            # Owners
            dbg("Exportando owners...", verbose, logf)
            dump_owners(f, cur, schema)

            # Reabilitar triggers/constraints enforcement
            f.write("\nSET session_replication_role = 'origin';\n")

        # rename tmp -> final
        if os.path.exists(out_path):
            os.remove(out_path)
        os.rename(tmp_out, out_path)
        dbg(f"Backup finalizado: {out_path}", verbose, logf)
    except Exception as e:
        dbg(f"ERRO durante o backup: {e}", True, logf)
        if logf:
            logf.write("TRACEBACK geral:\n")
            traceback.print_exc(file=logf)
            logf.close()
        # se tmp existir, remove para evitar falsos positivos
        try:
            if os.path.exists(tmp_out):
                os.remove(tmp_out)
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
        conn.autocommit = True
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
    parser = argparse.ArgumentParser(description="Backup PostgreSQL (psycopg2) - robust (corrigido)")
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
        dump_database(outpath, gzip_mode=args.gzip, schema=args.schema, skip_tables=set(args.skip_table),
                      skip_errors=args.skip_errors, single_table=args.table, verbose=args.verbose, log_path=args.log_file)
    except Exception:
        print("❌ Backup interrompido com erro. Veja o log (se especificado com --log-file) ou a saída acima.", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
