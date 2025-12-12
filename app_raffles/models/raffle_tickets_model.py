# app_raffles/models/raffle_tickets_model.py
import uuid
from django.conf import settings
from django.db import models
from app_raffles.models import Raffle

class RaffleTicketQuerySet(models.QuerySet):
    def available(self):
        return self.filter(status=RaffleTicket.Status.AVAILABLE)

    def reserved(self):
        return self.filter(status=RaffleTicket.Status.RESERVED)

    def purchased(self):
        return self.filter(status=RaffleTicket.Status.PURCHASED)

    def canceled(self):
        return self.filter(status=RaffleTicket.Status.CANCELED)


class RaffleTicket(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Disponível"
        RESERVED = "reserved", "Reservado"
        PURCHASED = "purchased", "Comprado"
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
        db_index=True
    )

    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.CASCADE,
        related_name="tickets",
        verbose_name="Rifa",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="raffle_tickets",
        verbose_name="Usuário",
        null=True,
        blank=True,
        help_text="Usuário que reservou/comprou o bilhete (vazio = ainda disponível).",
    )

    order = models.ForeignKey(
        "app_orders.Order",
        on_delete=models.PROTECT,
        related_name="tickets",
        verbose_name="Pedido",
        null=True,
        blank=True,
        help_text="Pedido associado ao bilhete (após confirmação do checkout).",
    )

    checkout = models.ForeignKey(
        "app_checkout.Checkout",
        on_delete=models.SET_NULL,
        related_name="tickets",
        verbose_name="Checkout",
        null=True,
        blank=True,
        help_text="Checkout que reservou este bilhete (temporário até confirmação).",
    )

    number = models.PositiveIntegerField(
        "Número do bilhete",
        help_text="Número sequencial do bilhete dentro da rifa.",
    )

    status = models.CharField(
        "Status",
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )

    reserved_until = models.DateTimeField(
        "Reservado até",
        null=True,
        blank=True,
        help_text="Data/hora limite para a reserva deste bilhete (se aplicável).",
    )

    purchased_at = models.DateTimeField(
        "Comprado em",
        null=True,
        blank=True,
        help_text="Data/hora em que o bilhete foi efetivamente pago/comprado.",
    )

    created_at = models.DateTimeField(
        "Criado em",
        auto_now_add=True,
    )

    objects = RaffleTicketQuerySet.as_manager()

    class Meta:
        db_table = "app_raffles_tickets"
        ordering = ["number"]
        verbose_name = "Bilhete da rifa"
        verbose_name_plural = "Bilhetes da rifa"
        constraints = [
            models.UniqueConstraint(
                fields=["raffle", "number"],
                name="unique_ticket_number_per_raffle",
            ),
        ]
        indexes = [
            models.Index(
                fields=["raffle", "status"],
                name="idx_raffle_ticket_status",
            ),
            models.Index(
                fields=["order"],
                name="idx_raffle_ticket_order",
            ),
            models.Index(
                fields=["checkout"],
                name="idx_raffle_ticket_checkout",
            ),
        ]

    def __str__(self) -> str:
        return f"Bilhete {self.number} - {self.raffle.title}"

    @property
    def is_available(self) -> bool:
        return self.status == self.Status.AVAILABLE

    @property
    def is_reserved(self) -> bool:
        return self.status == self.Status.RESERVED

    @property
    def is_purchased(self) -> bool:
        return self.status == self.Status.PURCHASED
