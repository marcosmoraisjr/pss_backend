import uuid

from django.db import models

from app_orders.models.order_models import Order


class OrderPaymentQuerySet(models.QuerySet):
    def pending(self):
        return self.filter(status=OrderPayment.Status.PENDING)

    def processing(self):
        return self.filter(status=OrderPayment.Status.PROCESSING)

    def paid(self):
        return self.filter(status=OrderPayment.Status.PAID)

    def failed(self):
        return self.filter(status=OrderPayment.Status.FAILED)

    def refunded(self):
        return self.filter(status=OrderPayment.Status.REFUNDED)

    def canceled(self):
        return self.filter(status=OrderPayment.Status.CANCELED)


class OrderPayment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        PROCESSING = "processing", "Processando"
        PAID = "paid", "Pago"
        FAILED = "failed", "Falhou"
        REFUNDED = "refunded", "Reembolsado"
        CANCELED = "canceled", "Cancelado"

    class PaymentMethod(models.TextChoices):
        PIX = "pix", "Pix"
        CREDIT_CARD = "credit_card", "Cartão de crédito"
        BOLETO = "boleto", "Boleto"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Pedido",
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

    payment_gateway = models.CharField(
        "Gateway de pagamento",
        max_length=50,
        help_text="Identificador do gateway",
    )

    amount = models.PositiveIntegerField(
        "Valor",
        help_text="Valor da tentativa de pagamento em centavos.",
    )

    amount_paid = models.PositiveIntegerField(
        "Valor pago",
        null=True,
        blank=True,
        help_text="Valor efetivamente pago em centavos.",
    )

    gateway_transaction_id = models.CharField(
        "ID da transação no gateway",
        max_length=100,
        null=True,
        blank=True,
        db_index=True,
        help_text="ID de referência do pagamento no gateway.",
    )

    gateway_payload = models.JSONField(
        "Payload do gateway",
        null=True,
        blank=True,
        help_text="Payload bruto retornado pelo gateway (JSON).",
    )

    error_code = models.CharField(
        "Código de erro",
        max_length=100,
        null=True,
        blank=True,
        help_text="Código de erro retornado pelo gateway em caso de falha.",
    )

    error_message = models.TextField(
        "Mensagem de erro",
        null=True,
        blank=True,
        help_text="Mensagem de erro retornada pelo gateway em caso de falha.",
    )

    # Campos específicos de cartão de crédito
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
        default=1,
        help_text="Número de parcelas.",
    )

    # Campos específicos de PIX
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

    # Campos de controle temporal
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    paid_at = models.DateTimeField("Pago em", null=True, blank=True)
    expires_at = models.DateTimeField("Expira em", null=True, blank=True)

    objects = OrderPaymentQuerySet.as_manager()

    class Meta:
        db_table = "app_order_payments"
        ordering = ["-created_at"]
        verbose_name = "Pagamento do Pedido"
        verbose_name_plural = "Pagamentos dos Pedidos"
        indexes = [
            models.Index(fields=["order", "status"]),
            models.Index(fields=["status", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"Pagamento {self.id} - Pedido {self.order.order_code} - {self.get_status_display()}"

    @property
    def is_paid(self) -> bool:
        return self.status == self.Status.PAID

    @property
    def is_pending(self) -> bool:
        return self.status == self.Status.PENDING

    @property
    def is_failed(self) -> bool:
        return self.status == self.Status.FAILED
