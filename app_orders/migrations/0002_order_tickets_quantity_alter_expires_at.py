# Generated manually - Add tickets_quantity field and alter expires_at default

from datetime import timedelta
from django.db import migrations, models
from django.utils import timezone


def get_default_expires_at():
    return timezone.now() + timedelta(minutes=15)


class Migration(migrations.Migration):

    dependencies = [
        ('app_orders', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='tickets_quantity',
            field=models.PositiveIntegerField(
                default=0,
                help_text='Quantidade de bilhetes reservados neste pedido.',
                verbose_name='Quantidade de bilhetes',
            ),
        ),
        migrations.AlterField(
            model_name='order',
            name='expires_at',
            field=models.DateTimeField(
                default=get_default_expires_at,
                help_text='Data/hora em que a reserva expira.',
                verbose_name='Expira em',
            ),
        ),
    ]
