#!/usr/bin/env python3
# coding: utf-8
"""
.exec_backup_postgres.py - Backup PostgreSQL (psycopg2) - robusto contra colunas 'dropped' e sequences problemáticas

Principais características:
- Detecta tabelas e escreve schema (CREATE TABLE + PK)
- Exporta dados via COPY, com fallback SELECT/CSV
- Detecta colunas serial/nextval e ajusta sequences com setval(...)
- Usa cursor isolado para inspeção do catálogo (evita efeitos colaterais)
- Filtra colunas marcadas como 'attisdropped' para evitar nomes do tipo "........pg.dropped.2........"
- Log detalhado e comportamento tolerante a erros (opcional --skip-errors)
"""
import os
import sys
import argparse
import datetime
import gzip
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
    """
    Detecta colunas serial/nextval de forma robusta:
    - usa um cursor isolado (cur.connection.cursor()) para evitar conflitos
    - consulta pg_attribute/pg_class/pg_namespace filtrando attisdropped = false
    - chama pg_get_serial_sequence por coluna dentro de try/except para continuar em caso de problemas
    Retorna lista de (table, column, sequence_name).
    """
    found = []
    conn = getattr(cur, 'connection', None)
    if conn is None:
        # fallback: usa o cursor recebido
        scan_cur = cur
    else:
        scan_cur = conn.cursor()

    try:
        # localizar potenciais colunas serial a partir do catálogo (filtrando colunas "dropped")
        scan_cur.execute("""
            SELECT c.relname::text AS table_name,
                   a.attname::text  AS column_name
            FROM pg_attribute a
            JOIN pg_class c ON a.attrelid = c.oid
            JOIN pg_namespace n ON c.relnamespace = n.oid
            WHERE n.nspname = %s
              AND a.attnum > 0
              AND NOT a.attisdropped
            ORDER BY c.relname, a.attnum;
        """, (schema,))
        candidates = scan_cur.fetchall()
    except Exception as e:
        # em caso de falha no catálogo, registra e retorna vazio (não interrompe o backup)
        try:
            if conn and conn and conn.closed == 0:
                # tenta usar o cursor original para fallback por information_schema
                cur.execute("""
                    SELECT table_name, column_name
                    FROM information_schema.columns
                    WHERE table_schema = %s
                      AND column_default LIKE 'nextval(%'
                    ORDER BY table_name, ordinal_position;
                """, (schema,))
                candidates = cur.fetchall()
            else:
                candidates = []
        except Exception:
            candidates = []

    # Se não houver candidatos, retorna vazio
    if not candidates:
        # se possível, tentamos uma busca direta por columns com column_default LIKE nextval
        try:
            scan_cur.execute("""
                SELECT table_name, column_name
                FROM information_schema.columns
                WHERE table_schema = %s
                  AND column_default LIKE 'nextval(%'
                ORDER BY table_name, ordinal_position;
            """, (schema,))
            candidates = scan_cur.fetchall()
        except Exception:
            candidates = []

    # Para cada candidate, ver se column_default tem nextval(...) ou se pg_get_serial_sequence devolve uma sequence
    for table, col in candidates:
        seq = None
        try:
            # verificar column_default primeiro (information_schema) - mais seguro
            scan_cur.execute("""
                SELECT column_default
                FROM information_schema.columns
                WHERE table_schema=%s AND table_name=%s AND column_name=%s
                LIMIT 1
            """, (schema, table, col))
            r = scan_cur.fetchone()
            if r and r[0]:
                cd = str(r[0])
                if 'nextval' in cd:
                    # extrair conteúdo entre nextval('...'
                    import re
                    m = re.search(r"nextval\('([^']+)'::regclass\)", cd)
                    if m:
                        seq = m.group(1)
            # se não encontramos via column_default, tentamos pg_get_serial_sequence (isolar em try)
            if not seq:
                try:
                    scan_cur.execute("SELECT pg_get_serial_sequence(%s, %s)", (f'{schema}.{table}', col))
                    rr = scan_cur.fetchone()
                    if rr and rr[0]:
                        seq = rr[0]
                except Exception:
                    # ignora erro nessa coluna e continua
                    seq = None
        except Exception:
            # qualquer erro isolado => ignorar esta coluna e continuar
            seq = None

        if seq:
            found.append((table, col, seq))

    # fechar cursor auxiliar se foi criado aqui
    if conn is not None and scan_cur is not cur:
        try:
            scan_cur.close()
        except Exception:
            pass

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
        return '\\x' + value.hex()
    s = str(value)
    if any(ch in s for ch in [',', '"', '\n', '\r']):
        s = '"' + s.replace('"', '""') + '"'
    return s

def export_table_data_copy(target, cur, schema, table, verbose=False, logf=None):
    try:
        cur.execute(sql.SQL("SELECT * FROM {}.{} LIMIT 0").format(sql.Identifier(schema), sql.Identifier(table)))
        columns = [desc[0] for desc in cur.description] if cur.description else []
    except Exception as e:
        # se não conseguir obter descrição, aborta export desta tabela (mas permite skip_errors upstream)
        raise RuntimeError(f"Falha ao obter colunas de {schema}.{table}: {e}")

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
        try:
            cur.execute(sql.SQL("SELECT * FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table)))
            rows = cur.fetchall()
            for row in rows:
                vals = [safe_text_for_csv(v) for v in row]
                target.write(",".join(vals) + "\n")
            target.write("\\.\n")
        except Exception as ex:
            dbg(f"    ERRO no fallback SELECT para {schema}.{table}: {ex}", verbose, logf)
            raise

def write_sequences_setval(target, cur, schema, logf=None):
    try:
        serials = find_serial_columns(cur, schema)
    except Exception as e:
        # proteção geral: se algo falhar na detecção, só registra e retorna
        if logf:
            logf.write(f"{datetime.datetime.now().isoformat()} NOTE: Falha ao detectar serials: {e}\n")
        target.write(f"-- NOTE: Falha ao detectar serials: {e}\n")
        return

    if not serials:
        if logf:
            logf.write(f"{datetime.datetime.now().isoformat()} NOTE: Nenhuma sequence detectada no schema {schema}\n")
        return

    target.write("\n-- Ajuste de sequences\n")
    for table, col, seq in serials:
        if not seq:
            target.write(f"-- NOTE: Sequence não encontrada para {schema}.{table}.{col}\n")
            if logf:
                logf.write(f"{datetime.datetime.now().isoformat()} NOTE: Sequence não encontrada para {schema}.{table}.{col}\n")
            continue
        try:
            # Protegemos a consulta MAX(...) contra nomes estranhos usando sql.Identifier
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
            else:
                target.write(f"-- NOTE: Resultado inesperado ao obter MAX() para {schema}.{table}.{col}. Usando 0.\n")

            safe_seq = str(seq).replace("'", "''")
            target.write(f"SELECT setval('{safe_seq}', {maxv}, true);\n")
        except Exception as e:
            # se MAX falhar (por exemplo coluna inexistente na prática), log e continua
            target.write(f"-- NOTE: falha ao ajustar sequence para {schema}.{table}.{col}: {e}\n")
            if logf:
                logf.write(f"{datetime.datetime.now().isoformat()} NOTE: falha ao ajustar sequence para {schema}.{table}.{col}: {e}\n")
            continue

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
                write_sequences_setval(f, cur, schema, logf=logf)
            except Exception as e:
                dbg(f"ERRO geral ao processar sequences: {e}", verbose, logf)
                if logf:
                    logf.write("TRACEBACK sequences (geral):\n")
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
    parser = argparse.ArgumentParser(description="Backup PostgreSQL (psycopg2) - robust")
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
