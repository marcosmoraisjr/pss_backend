from django.db import migrations

SQL = r"""
DO $$
DECLARE
  _max bigint;
  seq_name text := 'app_orders_id_code_seq';
BEGIN
  -- Calcula o maior id_code existente
  SELECT COALESCE(MAX(id_code), 0) INTO _max FROM app_orders;

  -- Cria a sequence se ainda não existir
  IF NOT EXISTS (
    SELECT 1 FROM pg_class WHERE relkind = 'S' AND relname = seq_name
  ) THEN
    EXECUTE format('CREATE SEQUENCE %I START WITH %s', seq_name, _max + 1);
  END IF;

  -- Atualiza registros com id_code NULL
  EXECUTE format('UPDATE app_orders SET id_code = nextval(%L) WHERE id_code IS NULL', seq_name);

  -- Define default para novos registros
  EXECUTE format('ALTER TABLE app_orders ALTER COLUMN id_code SET DEFAULT nextval(%L)', seq_name);

  -- Vincula sequence à coluna
  EXECUTE format('ALTER SEQUENCE %I OWNED BY app_orders.id_code', seq_name);

  -- Torna a coluna NOT NULL
  EXECUTE 'ALTER TABLE app_orders ALTER COLUMN id_code SET NOT NULL';
END $$;
"""

class Migration(migrations.Migration):

    dependencies = [
        ('app_orders', '0002_order_id_code'),
    ]

    operations = [
        migrations.RunSQL(SQL)
    ]
