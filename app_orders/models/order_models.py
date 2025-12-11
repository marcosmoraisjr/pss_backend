import uuid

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
        PAID = "paid", "Pago"
        CANCELED = "canceled", "Cancelado"
        EXPIRED = "expired", "Expirado"
        FAILED = "failed", "Falhou"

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
        db_index=True,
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

    total_amount = models.PositiveIntegerField(
        "Valor total",
        help_text="Valor total do pedido em centavos (ex.: R$ 10,00 = 1000).",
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

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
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

    @property
    def successful_payment(self):
        """Retorna o pagamento bem-sucedido do pedido, se existir."""
        return self.payments.filter(status="paid").first()

    @property
    def latest_payment(self):
        """Retorna a última tentativa de pagamento do pedido."""
        return self.payments.order_by("-created_at").first()

    @property
    def payment_attempts_count(self) -> int:
        """Retorna o número de tentativas de pagamento."""
        return self.payments.count()
