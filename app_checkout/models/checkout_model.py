# app_checkout/models/checkout_model.py
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from app_raffles.models import Raffle


DEFAULT_CHECKOUT_EXPIRATION_MINUTES = 15


def get_default_expires_at():
    return timezone.now() + timedelta(minutes=DEFAULT_CHECKOUT_EXPIRATION_MINUTES)


class CheckoutQuerySet(models.QuerySet):
    def pending(self):
        return self.filter(status=Checkout.Status.PENDING)

    def completed(self):
        return self.filter(status=Checkout.Status.COMPLETED)

    def expired(self):
        return self.filter(status=Checkout.Status.EXPIRED)

    def canceled(self):
        return self.filter(status=Checkout.Status.CANCELED)

    def active(self):
        """Retorna checkouts pendentes que ainda não expiraram."""
        return self.filter(
            status=Checkout.Status.PENDING,
            expires_at__gt=timezone.now(),
        )


class Checkout(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        COMPLETED = "completed", "Concluído"
        EXPIRED = "expired", "Expirado"
        CANCELED = "canceled", "Cancelado"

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
        related_name="checkouts",
        verbose_name="Usuário",
    )

    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.PROTECT,
        related_name="checkouts",
        verbose_name="Rifa",
    )

    status = models.CharField(
        "Status",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    tickets_quantity = models.PositiveIntegerField(
        "Quantidade de bilhetes",
        help_text="Quantidade de bilhetes reservados neste checkout.",
    )

    total_amount = models.PositiveIntegerField(
        "Valor total",
        help_text="Valor total em centavos (ex.: R$ 10,00 = 1000).",
    )

    # Relacionamento com o Order (preenchido quando checkout é confirmado)
    order = models.OneToOneField(
        "app_orders.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="checkout",
        verbose_name="Pedido",
        help_text="Pedido gerado a partir deste checkout (após confirmação).",
    )

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    expires_at = models.DateTimeField(
        "Expira em",
        default=get_default_expires_at,
        help_text="Data/hora em que a reserva expira.",
    )
    completed_at = models.DateTimeField(
        "Concluído em",
        null=True,
        blank=True,
        help_text="Data/hora em que o checkout foi concluído (virou Order).",
    )

    objects = CheckoutQuerySet.as_manager()

    class Meta:
        db_table = "app_checkouts"
        ordering = ["-created_at"]
        verbose_name = "Checkout"
        verbose_name_plural = "Checkouts"
        indexes = [
            models.Index(
                fields=["user", "status"],
                name="idx_checkout_user_status",
            ),
            models.Index(
                fields=["raffle", "status"],
                name="idx_checkout_raffle_status",
            ),
            models.Index(
                fields=["expires_at"],
                name="idx_checkout_expires_at",
            ),
        ]

    def __str__(self) -> str:
        return f"Checkout {self.id} - {self.user} - {self.raffle.title}"

    @property
    def is_pending(self) -> bool:
        return self.status == self.Status.PENDING

    @property
    def is_completed(self) -> bool:
        return self.status == self.Status.COMPLETED

    @property
    def is_expired(self) -> bool:
        return self.status == self.Status.EXPIRED

    @property
    def is_active(self) -> bool:
        """Retorna True se o checkout está pendente e não expirou."""
        return self.is_pending and self.expires_at > timezone.now()

    @property
    def seconds_remaining(self) -> int:
        """Retorna os segundos restantes até expirar (0 se já expirou)."""
        if not self.is_pending:
            return 0
        delta = self.expires_at - timezone.now()
        return max(0, int(delta.total_seconds()))
