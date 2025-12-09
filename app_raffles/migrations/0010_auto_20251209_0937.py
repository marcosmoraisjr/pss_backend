from django.db import migrations

SQL = r"""
DO $$
DECLARE
  _max bigint;
  seq_name text := 'app_raffles_tickets_id_code_seq';
BEGIN
  SELECT COALESCE(MAX(id_code), 0) INTO _max FROM app_raffles_tickets;

  IF NOT EXISTS (
    SELECT 1 FROM pg_class WHERE relkind = 'S' AND relname = seq_name
  ) THEN
    EXECUTE format('CREATE SEQUENCE %I START WITH %s', seq_name, _max + 1);
  END IF;

  EXECUTE format('UPDATE app_raffles_tickets SET id_code = nextval(%L) WHERE id_code IS NULL', seq_name);

  EXECUTE format('ALTER TABLE app_raffles_tickets ALTER COLUMN id_code SET DEFAULT nextval(%L)', seq_name);

  EXECUTE format('ALTER SEQUENCE %I OWNED BY app_raffles_tickets.id_code', seq_name);

  EXECUTE 'ALTER TABLE app_raffles_tickets ALTER COLUMN id_code SET NOT NULL';
END $$;
"""

class Migration(migrations.Migration):

    dependencies = [
        ('app_raffles', '0009_auto_20251209_0936'),
    ]

    operations = [
        migrations.RunSQL(SQL)
    ]
