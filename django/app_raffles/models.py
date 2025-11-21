import uuid
from django.core.paginator import Paginator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from app_raffles.managers import RaffleManager

class RaffleStatus(models.TextChoices):
    DRAFT = "draft", "Rascunho"
    ACTIVE = "active", "Ativa"
    FINISHED = "finished", "Finalizada"
    CANCELED = "canceled", "Cancelada"


class Raffle(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    title = models.CharField(
        verbose_name="Título",
    )

    slug = models.SlugField(
        unique=True,
        verbose_name="Slug",
        help_text="Gerado automaticamente a partir do título.",
    )

    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="Descrição",
    )

    ticket_price = models.PositiveIntegerField(
        verbose_name="Preço do bilhete",
    )

    max_tickets = models.PositiveIntegerField(
        verbose_name="Quantidade máxima de bilhetes",
        help_text="Cada bilhete é um número, ou seja, máximo de 90 mil bilhetes serão 90 mil números, de 1 até 90 mil",
    )

    max_tickets_per_user = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name="Máximo de bilhetes por usuário",
        help_text="Vazio = sem limite.",
    )

    draw_at = models.DateTimeField(
        verbose_name="Data/hora do sorteio",
    )

    status = models.CharField(
        choices=RaffleStatus.choices,
        default=RaffleStatus.DRAFT,
        verbose_name="Status",
    )

    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        verbose_name="Criado em",
    )

    updated_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="Atualizado em",
    )
    
    objects = RaffleManager()  

    class Meta:
        db_table = "raffles"
        ordering = ("-created_at",)
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"
        constraints = [
            models.CheckConstraint(
                check=models.Q(max_tickets__gt=0),
                name="raffles_max_tickets_gt_0",
            ),
            models.CheckConstraint(
                check=models.Q(max_tickets_per_user__isnull=True)
                | models.Q(max_tickets_per_user__gt=0),
                name="raffles_max_tickets_per_user_null_or_gt_0",
            ),
        ]

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()

        if not self.slug and self.title:
            base_slug = slugify(self.title)
            slug = base_slug
            num = 1

            while (
                Raffle.objects.filter(slug=slug)
                .exclude(pk=self.pk)
                .exists()
            ):
                num += 1
                slug = f"{base_slug}-{num}"

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self) -> str:
        if self.title:
            return self.title
        if self.slug:
            return f"Rifa {self.slug}"
        return f"Rifa {self.pk}"


class RaffleImage(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="Rifa",
    )

    image_url = models.TextField(
        verbose_name="URL da imagem",
        help_text="URL ou caminho do arquivo da imagem.",
    )

    sort_order = models.IntegerField(
        default=0,
        verbose_name="Ordem",
    )

    created_at = models.DateTimeField(
        default=timezone.now,
        editable=False,
        verbose_name="Criado em",
    )

    class Meta:
        db_table = "raffle_images"
        ordering = ("sort_order", "created_at")
        verbose_name = "Imagem da rifa"
        verbose_name_plural = "Imagens da rifa"

    def __str__(self) -> str:
        raffle_title = getattr(self.raffle, "title", None) or "Rifa"
        return f"{raffle_title} - Imagem {self.sort_order}"
