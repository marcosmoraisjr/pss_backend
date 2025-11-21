import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


# ============================
# ENUMS
# ============================
class OrderStatus(models.TextChoices):
    PENDING = "pending", "Pendente"
    PAID = "paid", "Pago"
    CANCELED = "canceled", "Cancelado"
    EXPIRED = "expired", "Expirado"
    FAILED = "failed", "Falhou"


class PaymentMethod(models.TextChoices):
    PIX = "pix", "PIX"
    CREDIT_CARD = "credit_card", "Cartão de crédito"
    BOLETO = "boleto", "Boleto"
    OTHER = "other", "Outro"


class TicketStatus(models.TextChoices):
    RESERVED = "reserved", "Reservado"
    PAID = "paid", "Pago"
    CANCELED = "canceled", "Cancelado"
    EXPIRED = "expired", "Expirado"


# ============================
# MODELO: Order (Pedido)
# ============================
class Order(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="orders",
        verbose_name="Usuário",
    )

    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING,
        verbose_name="Status",
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        verbose_name="Método de pagamento",
    )

    # Valores em centavos
    total_amount = models.PositiveIntegerField(
        verbose_name="Valor total (centavos)",
        help_text="Valor total em centavos. Ex: R$ 9,99 -> 999.",
    )

    amount_paid = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name="Valor pago (centavos)",
        help_text="Valor efetivamente pago em centavos, se aplicável.",
    )

    # Gateway
    payment_gateway = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Gateway de pagamento",
        help_text="Ex: stripe, mercadopago, pagarme...",
    )

    gateway_transaction_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="ID da transação no gateway",
    )

    gateway_payload = models.JSONField(
        blank=True,
        null=True,
        verbose_name="Payload do gateway",
        help_text="Resposta bruta do gateway, para logs/debug.",
    )

    # Cartão de crédito
    card_last4 = models.CharField(
        max_length=4,
        blank=True,
        null=True,
        verbose_name="Últimos 4 dígitos do cartão",
    )

    card_brand = models.CharField(
        max_length=30,
        blank=True,
        null=True,
        verbose_name="Bandeira do cartão",
    )

    card_holder_name = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Nome no cartão",
    )

    installments = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        verbose_name="Número de parcelas",
    )

    # PIX
    pix_qr_code_payload = models.TextField(
        blank=True,
        null=True,
        verbose_name="Payload PIX (copia e cola)",
    )

    pix_qr_code_image_url = models.TextField(
        blank=True,
        null=True,
        verbose_name="URL da imagem do QRCode PIX",
    )

    pix_expires_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Expiração do PIX",
    )

    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        verbose_name="Criado em",
    )

    updated_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="Atualizado em",
    )

    paid_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Pago em",
    )

    expires_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Expira em",
    )

    class Meta:
        db_table = "orders"
        ordering = ("-created_at",)
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        indexes = [
            models.Index(fields=("user",), name="orders_user_idx"),
            models.Index(fields=("status",), name="orders_status_idx"),
            models.Index(fields=("payment_method",), name="orders_payment_method_idx"),
        ]

    def __str__(self) -> str:
        return f"Pedido {self.id} - {self.user}"

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        super().save(*args, **kwargs)