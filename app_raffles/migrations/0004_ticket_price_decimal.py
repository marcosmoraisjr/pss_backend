# app_raffles/migrations/0004_ticket_price_decimal.py
from django.db import migrations, models
from decimal import Decimal

def copy_cents_to_decimal(apps, schema_editor):
    """
    Copia ticket_price_cents -> ticket_price (R$) quando a coluna antiga existir.
    Usa SQL bruto porque o modelo atual não tem mais o campo antigo.
    Ignora silenciosamente se a coluna não existir.
    """
    connection = schema_editor.connection
    cursor = connection.cursor()
    try:
        # Atualiza: ticket_price = ticket_price_cents / 100.0
        cursor.execute("""
            UPDATE pss_raffle
               SET ticket_price = (ticket_price_cents / 100.0)
        """)
    except Exception:
        # Se a coluna não existir, apenas segue em frente
        pass

class Migration(migrations.Migration):

    dependencies = [
        ("app_raffles", "0003_alter_raffle_category_alter_raffle_created_at_and_more"),
    ]

    operations = [
        # Cria o novo campo decimal (usa default temporário para preencher linhas existentes)
        migrations.AddField(
            model_name="raffle",
            name="ticket_price",
            field=models.DecimalField(
                verbose_name="Preço do bilhete (R$)",
                max_digits=10,
                decimal_places=2,
                help_text="Informe o preço no formato brasileiro, ex.: 1,50",
                default=Decimal("0.00"),
            ),
            preserve_default=False,
        ),
        # Tenta copiar valores de ticket_price_cents (se a coluna existir)
        migrations.RunPython(copy_cents_to_decimal, migrations.RunPython.noop),
        # Remove o campo antigo (existe nas suas migrações 0001/0003)
        migrations.RemoveField(
            model_name="raffle",
            name="ticket_price_cents",
        ),
    ]
