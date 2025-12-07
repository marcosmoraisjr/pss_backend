import uuid
from django.db import models


class PaymentQuerySet(models.QuerySet):
    def successful(self):
        return self.filter(status=Payment.Status.PAID)

    def failed(self):
        return self.filter(status=Payment.Status.FAILED)

    def pix(self):
        return self.filter(payment_method=Payment.PaymentMethod.PIX)

    def credit_card(self):
        return self.filter(payment_method=Payment.PaymentMethod.CREDIT_CARD)


class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        AUTHORIZED = "authorized", "Autorizado"
        PAID = "paid", "Pago"
        CANCELED = "canceled", "Cancelado"
        EXPIRED = "expired", "Expirado"
        FAILED = "failed", "Falha"
        REFUNDED = "refunded", "Estornado"
        CHARGEBACK = "chargeback", "Chargeback"

    class PaymentMethod(models.TextChoices):
        PIX = "pix", "Pix"
        CREDIT_CARD = "credit_card", "Cartão de crédito"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.ForeignKey(
        "app_orders.Order",        
        on_delete=models.CASCADE,
        related_name="payments",
    )

    attempt_number = models.PositiveIntegerField(default=1)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PaymentMethod.choices,
    )

    amount = models.PositiveIntegerField()

    gateway_fee = models.PositiveIntegerField(default=0)
    gateway_commission = models.PositiveIntegerField(default=0)

    seller_commission_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    seller_commission_amount = models.PositiveIntegerField(default=0)

    payment_gateway = models.CharField(max_length=50)
    gateway_transaction_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    gateway_payload = models.JSONField(null=True, blank=True)

    card_last4 = models.CharField(max_length=4, null=True, blank=True)
    card_brand = models.CharField(max_length=50, null=True, blank=True)
    card_holder_name = models.CharField(max_length=255, null=True, blank=True)
    installments = models.PositiveIntegerField(null=True, blank=True)

    pix_qr_code_payload = models.TextField(null=True, blank=True)
    pix_qr_code_image_url = models.URLField(max_length=500, null=True, blank=True)
    pix_expires_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    objects = PaymentQuerySet.as_manager()

    class Meta:
        db_table = "app_order_payments"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"],
                condition=models.Q(status="paid"),
                name="unique_paid_payment_per_order",
            ),
        ]

    def __str__(self):
        return f"Pagamento {self.id} - Pedido {self.order.order_code}"
