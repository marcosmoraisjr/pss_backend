# app_raffles/models/raffle_images_model.py
import uuid
from django.db import models
from django.db.models import Max
from .raffle import Raffle


class RaffleImage(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    id_code = models.BigIntegerField(
        "Código",
        editable=False,
        db_index=True,
    )

    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.CASCADE,
        related_name="images",
    )

    image_data = models.BinaryField(
        "Dados da imagem",
        editable=False,
        null=True,
        blank=True,
    )

    content_type = models.CharField(
        "Tipo de conteúdo",
        max_length=50,
        default="image/png",
    )

    is_cover = models.BooleanField(
        "Principal",
        default=False,
        help_text="Capa da rifa",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "app_raffles_images"
        ordering = ["created_at"]
        verbose_name = "Imagem da rifa"
        verbose_name_plural = "Imagens da rifa"
        constraints = [
            # 🔒 Apenas uma imagem de capa por rifa
            models.UniqueConstraint(
                fields=["raffle"],
                condition=models.Q(is_cover=True),
                name="unique_cover_image_per_raffle",
            ),
            # 🔒 id_code sequencial POR rifa
            models.UniqueConstraint(
                fields=["raffle", "id_code"],
                name="unique_image_code_per_raffle",
            ),
        ]

    def __str__(self):
        return f"Imagem {self.id_code} da rifa {self.raffle.title}"

    def save(self, *args, **kwargs):
        """
        Gera id_code sequencial POR rifa.
        Se is_cover=True, desmarca as outras imagens da rifa como capa.
        Funciona corretamente no Admin Inline, API e scripts.
        """
        if not self.pk and not self.id_code:
            last_code = (
                RaffleImage.objects
                .filter(raffle=self.raffle)
                .aggregate(max_code=Max("id_code"))
                .get("max_code") or 0
            )
            self.id_code = last_code + 1

        # Desmarca outras capas da mesma rifa antes de salvar
        if self.is_cover:
            RaffleImage.objects.filter(
                raffle=self.raffle,
                is_cover=True,
            ).exclude(pk=self.pk).update(is_cover=False)

        super().save(*args, **kwargs)
