
# app_raffles/models/raffle_images_model.py
import uuid
from django.db import models
from .raffle import Raffle

class RaffleImage(models.Model):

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
        related_name="images",
    )

    image = models.ImageField(
        "Imagem",
        upload_to="raffles/%Y/%m/%d/",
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
            models.UniqueConstraint(
                fields=["raffle"],
                condition=models.Q(is_cover=True),
                name="unique_cover_image_per_raffle",
            ),
        ]

    def __str__(self):
        return f"Imagem da rifa {self.raffle.title}"
