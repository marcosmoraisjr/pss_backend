import uuid
from django.db import models
from django.utils.text import slugify


class RaffleQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Raffle.Status.ACTIVE)

    def finished(self):
        return self.filter(status=Raffle.Status.FINISHED)

    def draft(self):
        return self.filter(status=Raffle.Status.DRAFT)


class Raffle(models.Model):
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

    title = models.TextField(
        help_text="Título da rifa",
    )

    description = models.TextField(
        blank=True,
        help_text="Descrição detalhada da rifa",
    )

    slug = models.SlugField(
        max_length=255,
        unique=True,
        help_text="Identificador único na URL",
    )

    ticket_price = models.PositiveIntegerField(
        help_text="Preço do bilhete em centavos (ex: R$ 10,00 = 1000)",
    )

    max_tickets = models.PositiveIntegerField(
        help_text="Quantidade máxima de bilhetes da rifa",
    )

    max_tickets_per_user = models.PositiveIntegerField(
        help_text="Máximo de bilhetes por usuário",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text="Status atual da rifa",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = RaffleQuerySet.as_manager()

    class Meta:
        db_table = "app_raffles"
        ordering = ["-created_at"]
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Raffle.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
