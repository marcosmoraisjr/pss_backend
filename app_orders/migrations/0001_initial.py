# Generated manually to restore migration history

import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('app_raffles', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('id_code', models.BigIntegerField(db_index=True, editable=False, null=True, unique=True, verbose_name='Código')),
                ('order_code', models.CharField(db_index=True, help_text='Código curto do pedido usado em comunicações e URLs.', max_length=32, unique=True, verbose_name='Código do pedido')),
                ('status', models.CharField(choices=[('pending', 'Pendente'), ('paid', 'Pago'), ('canceled', 'Cancelado'), ('expired', 'Expirado'), ('failed', 'Falhou')], default='pending', max_length=20, verbose_name='Status')),
                ('total_amount', models.PositiveIntegerField(help_text='Valor total do pedido em centavos (ex.: R$ 10,00 = 1000).', verbose_name='Valor total')),
                ('seller_commission_percent', models.DecimalField(blank=True, decimal_places=2, help_text='Percentual de comissão do vendedor sobre o valor vendido (0–100).', max_digits=5, null=True, verbose_name='Comissão do vendedor (%)')),
                ('seller_commission_amount', models.PositiveIntegerField(default=0, help_text='Valor da comissão do vendedor em centavos.', verbose_name='Valor da comissão do vendedor')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Criado em')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Atualizado em')),
                ('paid_at', models.DateTimeField(blank=True, null=True, verbose_name='Pago em')),
                ('expires_at', models.DateTimeField(blank=True, null=True, verbose_name='Expira em')),
                ('raffle', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='app_raffles.raffle', verbose_name='Rifa')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='orders', to=settings.AUTH_USER_MODEL, verbose_name='Usuário')),
            ],
            options={
                'verbose_name': 'Pedido',
                'verbose_name_plural': 'Pedidos',
                'db_table': 'app_orders',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='OrderPayment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('status', models.CharField(choices=[('pending', 'Pendente'), ('processing', 'Processando'), ('paid', 'Pago'), ('failed', 'Falhou'), ('refunded', 'Reembolsado'), ('canceled', 'Cancelado')], default='pending', max_length=20, verbose_name='Status')),
                ('payment_method', models.CharField(choices=[('pix', 'Pix'), ('credit_card', 'Cartão de crédito'), ('boleto', 'Boleto')], max_length=30, verbose_name='Meio de pagamento')),
                ('payment_gateway', models.CharField(help_text='Identificador do gateway', max_length=50, verbose_name='Gateway de pagamento')),
                ('amount', models.PositiveIntegerField(help_text='Valor da tentativa de pagamento em centavos.', verbose_name='Valor')),
                ('amount_paid', models.PositiveIntegerField(blank=True, help_text='Valor efetivamente pago em centavos.', null=True, verbose_name='Valor pago')),
                ('gateway_transaction_id', models.CharField(blank=True, db_index=True, help_text='ID de referência do pagamento no gateway.', max_length=100, null=True, verbose_name='ID da transação no gateway')),
                ('gateway_payload', models.JSONField(blank=True, help_text='Payload bruto retornado pelo gateway (JSON).', null=True, verbose_name='Payload do gateway')),
                ('error_code', models.CharField(blank=True, help_text='Código de erro retornado pelo gateway em caso de falha.', max_length=100, null=True, verbose_name='Código de erro')),
                ('error_message', models.TextField(blank=True, help_text='Mensagem de erro retornada pelo gateway em caso de falha.', null=True, verbose_name='Mensagem de erro')),
                ('card_last4', models.CharField(blank=True, max_length=4, null=True, verbose_name='Últimos 4 dígitos do cartão')),
                ('card_brand', models.CharField(blank=True, max_length=50, null=True, verbose_name='Bandeira do cartão')),
                ('card_holder_name', models.CharField(blank=True, max_length=255, null=True, verbose_name='Nome no cartão')),
                ('installments', models.PositiveIntegerField(default=1, help_text='Número de parcelas.', verbose_name='Parcelas')),
                ('pix_qr_code_payload', models.TextField(blank=True, null=True, verbose_name='Payload do QR Code Pix')),
                ('pix_qr_code_image_url', models.URLField(blank=True, max_length=500, null=True, verbose_name='URL da imagem do QR Code Pix')),
                ('pix_expires_at', models.DateTimeField(blank=True, null=True, verbose_name='Expira em (Pix)')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Criado em')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Atualizado em')),
                ('paid_at', models.DateTimeField(blank=True, null=True, verbose_name='Pago em')),
                ('expires_at', models.DateTimeField(blank=True, null=True, verbose_name='Expira em')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payments', to='app_orders.order', verbose_name='Pedido')),
            ],
            options={
                'verbose_name': 'Pagamento do Pedido',
                'verbose_name_plural': 'Pagamentos dos Pedidos',
                'db_table': 'app_order_payments',
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['order', 'status'], name='app_order_p_order_i_e54012_idx'), models.Index(fields=['status', 'created_at'], name='app_order_p_status_939aa6_idx')],
            },
        ),
    ]
