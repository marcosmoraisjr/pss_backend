# app_raffles/models/raffle_sellers_model.py
import uuid
import secrets

from django.conf import settings
from django.db import models
from .raffle import Raffle


def generate_link_code() -> str:
    return secrets.token_urlsafe(6)  # ~8 caracteres


class RaffleSeller(models.Model):
   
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
        related_name="sellers",
        verbose_name="Rifa",
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="raffle_sellers",
        verbose_name="Vendedor",
    )

    commission_percent = models.DecimalField(
        "Comissão (%)",
        max_digits=5,
        decimal_places=2,
        help_text="Percentual de comissão sobre o valor vendido (0–100).",
    )

    commission_fixed = models.PositiveIntegerField(
        "Comissão fixa",
        null=True,
        blank=True,
        help_text="Valor fixo de comissão em centavos (opcional).",
    )

    link_code = models.CharField(
        "Código do link",
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Código único para identificação do link do vendedor.",
    )

    created_at = models.DateTimeField("Criado em", auto_now_add=True)

    class Meta:
        db_table = "app_raffles_sellers"
        ordering = ["-created_at"]
        verbose_name = "Link de vendedor da rifa"
        verbose_name_plural = "Links de vendedor das rifas"
        constraints = [
            models.UniqueConstraint(
                fields=["raffle", "user"],
                name="unique_seller_link_per_raffle_user",
            ),
        ]

    def __str__(self) -> str:
        return f"Link {self.link_code} - {self.raffle.title} ({self.user})"

    def save(self, *args, **kwargs):
        if not self.link_code:
            base_code = generate_link_code()
            code = base_code
            counter = 1

            while RaffleSeller.objects.filter(link_code=code).exists():
                code = f"{base_code}-{counter}"
                counter += 1

            self.link_code = code

        super().save(*args, **kwargs)

    def calculate_commission(self, *, amount_cents: int) -> int:
        from decimal import Decimal, ROUND_HALF_UP

        percent_part = Decimal("0")
        if self.commission_percent and self.commission_percent > 0:
            percent_part = (
                (Decimal(amount_cents) * self.commission_percent)
                / Decimal("100")
            ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

        fixed_part = self.commission_fixed or 0

        total = int(percent_part) + int(fixed_part)
        return max(total, 0)
