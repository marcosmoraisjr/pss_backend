import uuid
from django.conf import settings
from django.db import models
from django.db.models import Sum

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

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
    )

    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.PROTECT,
        related_name="orders",
    )

    order_code = models.CharField(max_length=32, unique=True, db_index=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    total_amount = models.PositiveIntegerField()

    seller_commission_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    seller_commission_amount = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    objects = OrderQuerySet.as_manager()

    class Meta:
        db_table = "app_orders"
        ordering = ["-created_at"]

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
    def amount_paid(self) -> int:
        return self.payments.filter(status="paid").aggregate(total=Sum("amount"))["total"] or 0
