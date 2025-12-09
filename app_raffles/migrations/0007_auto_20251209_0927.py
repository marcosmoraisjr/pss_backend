from django.db import migrations

SQL = r"""
DO $$
DECLARE
  _max bigint;
  seq_name text := 'app_raffles_id_code_seq';
BEGIN
  -- Calcula o maior id_code existente
  SELECT COALESCE(MAX(id_code), 0) INTO _max FROM app_raffles;

  -- Cria a sequence se não existir
  IF NOT EXISTS (
    SELECT 1 FROM pg_class WHERE relkind = 'S' AND relname = seq_name
  ) THEN
    EXECUTE format('CREATE SEQUENCE %I START WITH %s', seq_name, _max + 1);
  END IF;

  -- Atualiza registros antigos que tenham id_code NULL
  EXECUTE format(
    'UPDATE app_raffles SET id_code = nextval(%L) WHERE id_code IS NULL',
    seq_name
  );

  -- Define default para usar a sequence
  EXECUTE format(
    'ALTER TABLE app_raffles ALTER COLUMN id_code SET DEFAULT nextval(%L)',
    seq_name
  );

  -- Vincula a sequence à coluna
  EXECUTE format(
    'ALTER SEQUENCE %I OWNED BY app_raffles.id_code',
    seq_name
  );

  -- Torna o campo NOT NULL após corrigir os NULLs
  EXECUTE 'ALTER TABLE app_raffles ALTER COLUMN id_code SET NOT NULL';
END $$;
"""

class Migration(migrations.Migration):

    dependencies = [
        ('app_raffles', '0006_raffleticket_id_code'),
    ]

    operations = [
        migrations.RunSQL(SQL)
    ]
