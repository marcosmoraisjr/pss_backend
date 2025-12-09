import uuid
from decimal import Decimal
from typing import Optional

from django.conf import settings
from django.db import models

from app_raffles.models import Raffle


def generate_order_code() -> str:
    return uuid.uuid4().hex[:10].upper()


class OrderQuerySet(models.QuerySet):
    def pending(self):
        return self.filter(status=Order.Status.PENDING)

    def paid(self):
        return self.filter(status=Order.Status.PAID)

    def canceled(self):
        return self.filter(status=Order.Status.CANCELED)

    def expired(self):
        return self.filter(status=Order.Status.EXPIRED)

    def failed(self):
        return self.filter(status=Order.Status.FAILED)


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        PAID = "paid", "Paga"
        CANCELED = "canceled", "Cancelada"
        EXPIRED = "expired", "Expirada"
        FAILED = "failed", "Falha"

    class PaymentMethod(models.TextChoices):
        PIX = "pix", "Pix"
        CREDIT_CARD = "credit_card", "Cartão de crédito"
        BOLETO = "boleto", "Boleto"

   
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    id_code = models.BigIntegerField(
        "Código", 
        null=True, 
        unique=True, 
        editable=False, 
        db_index=True
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="Usuário",
    )

    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="Rifa",
    )

    order_code = models.CharField(
        "Código do pedido",
        max_length=32,
        unique=True,
        db_index=True,
        help_text="Código curto do pedido usado em comunicações e URLs.",
    )

    status = models.CharField(
        "Status",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    payment_method = models.CharField(
        "Meio de pagamento",
        max_length=30,
        choices=PaymentMethod.choices,
    )

    total_amount = models.PositiveIntegerField(
        "Valor total",
        help_text="Valor total do pedido em centavos (ex.: R$ 10,00 = 1000).",
    )

    gateway_fee = models.PositiveIntegerField(
        "Taxa do gateway",
        default=0,
        help_text="Taxas cobradas pelo gateway em centavos.",
    )

    amount_paid = models.PositiveIntegerField(
        "Valor pago",
        null=True,
        blank=True,
        help_text="Valor efetivamente pago em centavos.",
    )

    gateway_commission = models.PositiveIntegerField(
        "Comissão do gateway",
        default=0,
        help_text="Comissão total do gateway em centavos.",
    )

    seller_commission_percent = models.DecimalField(
        "Comissão do vendedor (%)",
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Percentual de comissão do vendedor sobre o valor vendido (0–100).",
    )

    seller_commission_amount = models.PositiveIntegerField(
        "Valor da comissão do vendedor",
        default=0,
        help_text="Valor da comissão do vendedor em centavos.",
    )

    payment_gateway = models.CharField(
        "Gateway de pagamento",
        max_length=50,
        help_text="Identificador do gateway",
    )

    gateway_transaction_id = models.CharField(
        "ID da transação no gateway",
        max_length=100,
        null=True,
        blank=True,
        help_text="ID de referência do pagamento no gateway.",
    )

    gateway_payload = models.JSONField(
        "Payload do gateway",
        null=True,
        blank=True,
        help_text="Payload bruto retornado pelo gateway (JSON).",
    )

    card_last4 = models.CharField(
        "Últimos 4 dígitos do cartão",
        max_length=4,
        null=True,
        blank=True,
    )

    card_brand = models.CharField(
        "Bandeira do cartão",
        max_length=50,
        null=True,
        blank=True,
    )

    card_holder_name = models.CharField(
        "Nome no cartão",
        max_length=255,
        null=True,
        blank=True,
    )

    installments = models.PositiveIntegerField(
        "Parcelas",
        null=True,
        blank=True,
        help_text="Número de parcelas.",
    )

    pix_qr_code_payload = models.TextField(
        "Payload do QR Code Pix",
        null=True,
        blank=True,
    )

    pix_qr_code_image_url = models.URLField(
        "URL da imagem do QR Code Pix",
        max_length=500,
        null=True,
        blank=True,
    )

    pix_expires_at = models.DateTimeField(
        "Expira em (Pix)",
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    paid_at = models.DateTimeField("Pago em", null=True, blank=True)
    expires_at = models.DateTimeField("Expira em", null=True, blank=True)

    objects = OrderQuerySet.as_manager()

    class Meta:
        db_table = "app_orders"
        ordering = ["-created_at"]
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"

    def __str__(self) -> str:
        return f"Pedido {self.order_code} - {self.user}"

    def save(self, *args, **kwargs):
        if not self.order_code:
            base_code = generate_order_code()
            code = base_code
            counter = 1

            while Order.objects.filter(order_code=code).exclude(pk=self.pk).exists():
                code = f"{base_code}-{counter}"
                counter += 1

            self.order_code = code

        super().save(*args, **kwargs)

    @property
    def is_paid(self) -> bool:
        return self.status == self.Status.PAID
