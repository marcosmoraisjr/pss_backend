import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from app_orders.models import Order


# ============================
# ENUMS
# ============================
class TicketStatus(models.TextChoices):
    RESERVED = "reserved", "Reservado"
    PAID = "paid", "Pago"
    CANCELED = "canceled", "Cancelado"
    EXPIRED = "expired", "Expirado"


# ============================
# MODELO: Ticket (Bilhete)
# ============================
class Ticket(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    raffle = models.ForeignKey(
        "app_raffles.Raffle",
        on_delete=models.CASCADE,
        related_name="tickets",
        verbose_name="Rifa",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        related_name="tickets",
        verbose_name="Usuário",
    )

    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="tickets",
        verbose_name="Pedido",
    )

    number = models.PositiveIntegerField(
        verbose_name="Número do bilhete",
        help_text="Número do bilhete dentro da rifa (1 até max_tickets).",
    )

    status = models.CharField(
        max_length=20,
        choices=TicketStatus.choices,
        default=TicketStatus.RESERVED,
        verbose_name="Status",
    )

    reserved_until = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Reserva válida até",
    )

    purchased_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Pago em",
    )

    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        verbose_name="Criado em",
    )

    class Meta:
        db_table = "tickets"
        ordering = ("-created_at",)
        verbose_name = "Bilhete"
        verbose_name_plural = "Bilhetes"
        indexes = [
            models.Index(fields=("raffle",), name="tickets_raffle_idx"),
            models.Index(fields=("user",), name="tickets_user_idx"),
            models.Index(fields=("order",), name="tickets_order_idx"),
        ]
        constraints = [
            # Número único por rifa enquanto estiver reservado/pago
            models.UniqueConstraint(
                fields=("raffle", "number"),
                condition=models.Q(
                    status__in=[
                        TicketStatus.RESERVED,
                        TicketStatus.PAID,
                    ]
                ),
                name="tickets_unique_raffle_number_when_active",
            ),
        ]