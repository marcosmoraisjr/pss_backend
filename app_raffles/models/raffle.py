# app_raffles/models/raffle.py
import uuid
from decimal import Decimal

from django.db import models
from django.db.models import Max
from django.utils.text import slugify
from django.conf import settings
from simple_history.models import HistoricalRecords


class RaffleQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Raffle.Status.ACTIVE)

    def finished(self):
        return self.filter(status=Raffle.Status.FINISHED)

    def draft(self):
        return self.filter(status=Raffle.Status.DRAFT)


class Raffle(models.Model):
    history = HistoricalRecords()

    class Status(models.TextChoices):
        DRAFT = "draft", "Rascunho"
        ACTIVE = "active", "Ativa"
        FINISHED = "finished", "Finalizada"
        CANCELED = "canceled", "Cancelada"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    id_code = models.BigIntegerField(
        "Código",
        unique=True,
        editable=False,
        db_index=True,
    )

    title = models.CharField(
        "Título da rifa",
        max_length=500,
        help_text="Título da rifa",
    )

    description = models.TextField(
        "Descrição",
        blank=True,
        help_text="Descrição detalhada da rifa",
    )

    slug = models.SlugField(
        "Slug",
        max_length=500,
        unique=True,
        help_text="Identificador único na URL",
    )

    ticket_price = models.PositiveIntegerField(
        "Preço do bilhete",
        help_text="Preço do bilhete em centavos (ex: R$ 10,00 = 1000)",
    )

    max_tickets = models.PositiveIntegerField(
        "Máx. de bilhetes",
        help_text="Quantidade máxima de bilhetes da rifa",
    )

    max_tickets_per_user = models.PositiveIntegerField(
        "Máx. por usuário",
        null=True,
        blank=True,
        help_text="Máximo de bilhetes por usuário (vazio = sem limite por usuário)",
    )

    digits_per_ticket = models.PositiveIntegerField(
        "Dígitos por bilhete",
        default=3,
        help_text="Quantidade fixa de dígitos que cada bilhete deve ter (ex: 3 → 001).",
    )

    # -------------------------
    # CAMPOS FINANCEIROS
    # -------------------------

    prize_cost = models.DecimalField(
        "Prize cost",
        max_digits=12,
        decimal_places=2,
        help_text="Cost of the prize being raffled (in BRL).",
    )

    expected_revenue = models.DecimalField(
        "Expected revenue",
        max_digits=12,
        decimal_places=2,
        editable=False,
        help_text="Expected total revenue if all tickets are sold.",
    )

    expected_profit = models.DecimalField(
        "Expected profit",
        max_digits=12,
        decimal_places=2,
        editable=False,
        help_text="Expected profit (expected revenue minus prize cost).",
    )

    # -------------------------

    status = models.CharField(
        "Status",
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_at = models.DateTimeField("Criada em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizada em", auto_now=True)

    ends_at = models.DateTimeField(
        "Encerra em",
        null=True,
        blank=True,
        help_text="Data/hora de término da rifa (opcional).",
    )

    winner_number = models.PositiveIntegerField(
        "Número vencedor",
        null=True,
        blank=True,
        help_text="Número do bilhete sorteado como vencedor (se já sorteado).",
    )

    winner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="won_raffles",
        verbose_name="Usuário vencedor",
        help_text="Usuário vencedor da rifa (se houver).",
    )

    objects = RaffleQuerySet.as_manager()

    class Meta:
        db_table = "app_raffles"
        ordering = ["-created_at"]
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # 🔹 GERA ID SEQUENCIAL (somente no CREATE)
        if not self.pk and not self.id_code:
            last_code = (
                Raffle.objects
                .aggregate(max_code=Max("id_code"))
                .get("max_code") or 0
            )
            self.id_code = last_code + 1

        # 🔹 GERA SLUG ÚNICO
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Raffle.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        # 🔹 CALCULA RECEITA E LUCRO ESPERADOS
        ticket_price_brl = Decimal(self.ticket_price) / Decimal("100")
        self.expected_revenue = ticket_price_brl * Decimal(self.max_tickets)
        self.expected_profit = self.expected_revenue - self.prize_cost

        super().save(*args, **kwargs)
