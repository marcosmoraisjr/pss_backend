from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, ImageOps


class Raffle(models.Model):
    """
    Define um item rifado com imagens, regras e status.
    """

    class Status(models.TextChoices):
        ATIVA = "ACTIVE", "Ativa"
        ENCERRADA = "CLOSED", "Encerrada"
        SORTEADA = "DRAWN", "Sorteada"

    class Category(models.TextChoices):
        ELETRONICOS = "ELETRONICS", "Eletrônicos"
        AUTOMOVEIS = "AUTOMOBILES", "Automóveis"
        MOTOS = "MOTORCYCLES", "Motos"
        OUTROS = "OTHER", "Outros"

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="raffles_created",
        verbose_name="Criado por",
    )

    # Dados do produto
    title = models.CharField("Título", max_length=150)
    description = models.TextField("Descrição", blank=True)
    category = models.CharField(
        "Categoria", max_length=20, choices=Category.choices, default=Category.OUTROS
    )

    # Imagens opcionais
    image_1 = models.ImageField("Imagem 1", upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_2 = models.ImageField("Imagem 2", upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_3 = models.ImageField("Imagem 3", upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_4 = models.ImageField("Imagem 4", upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_5 = models.ImageField("Imagem 5", upload_to="raffles/%Y/%m/", null=True, blank=True)

    # Regras da rifa
    digits = models.PositiveSmallIntegerField(
        "Quantidade de dígitos", help_text="Número de dígitos do bilhete (1 a 9)."
    )
    number_min = models.PositiveIntegerField("Número mínimo", default=0, editable=False)
    number_max = models.PositiveIntegerField("Número máximo", editable=False)
    ticket_price_cents = models.PositiveIntegerField(
        "Preço do bilhete (centavos)", help_text="Ex.: 1000 = R$10,00."
    )
    max_tickets_per_user = models.PositiveIntegerField(
        "Máximo de bilhetes por usuário",
        null=True,
        blank=True,
        help_text="Limite opcional de bilhetes por usuário.",
    )

    # Datas e status
    start_date = models.DateTimeField("Início")
    end_date = models.DateTimeField("Fim")
    status = models.CharField("Status", max_length=10, choices=Status.choices, default=Status.ATIVA)

    # Resultado
    winner_number = models.PositiveIntegerField("Número vencedor", null=True, blank=True)
    winner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raffles_won",
        verbose_name="Vencedor",
    )

    # Controle
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        db_table = "pss_raffle"
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"

    def __str__(self):
        return self.title

    # ======= Validações =======
    def clean(self):
        super().clean()

        if self.digits is None or not (1 <= int(self.digits) <= 9):
            raise ValidationError({"digits": "O campo 'Quantidade de dígitos' deve estar entre 1 e 9."})

        self.number_min = 0
        self.number_max = (10 ** int(self.digits)) - 1

        if not self.start_date:
            raise ValidationError({"start_date": "Informe a data de início."})
        if not self.end_date:
            raise ValidationError({"end_date": "Informe a data de encerramento."})
        if self.end_date <= self.start_date:
            raise ValidationError({"end_date": "A data de encerramento deve ser posterior à de início."})

        if self.winner_number is not None:
            if not (self.number_min <= self.winner_number <= self.number_max):
                raise ValidationError({
                    "winner_number": f"O número vencedor deve estar entre {self.number_min} e {self.number_max}."
                })

    # ======= Salvamento =======
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        self._resize_all_images()

    def _resize_all_images(self):
        for field_name in ("image_1", "image_2", "image_3", "image_4", "image_5"):
            field_file = getattr(self, field_name, None)
            if field_file and field_file.name:
                self._resize_one_image(field_file.path, (800, 600))

    @staticmethod
    def _resize_one_image(path: str, frame_size: tuple[int, int]):
        try:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img)
                img.thumbnail(frame_size, Image.Resampling.LANCZOS)
                save_kwargs = {"optimize": True}
                if img.format in ("JPEG", "JPG"):
                    save_kwargs["quality"] = 85
                img.save(path, **save_kwargs)
        except Exception:
            pass

    def digits_zero_format(self) -> str:
        return f"{{:0{self.digits}d}}"

    def format_number(self, n: int) -> str:
        return self.digits_zero_format().format(n)

    def generate_numbers_by_digits(self, batch_size: int = 10000) -> int:
        from .models import RaffleNumber
        start = 0
        end = (10 ** int(self.digits)) - 1
        total = end - start + 1
        current = start
        while current <= end:
            to = min(current + batch_size - 1, end)
            chunk = [RaffleNumber(raffle=self, number_value=i) for i in range(current, to + 1)]
            RaffleNumber.objects.bulk_create(chunk, ignore_conflicts=True)
            current = to + 1
        return total


class RaffleNumber(models.Model):
    raffle = models.ForeignKey(
        Raffle,
        on_delete=models.CASCADE,
        related_name="numbers",
        verbose_name="Rifa",
    )
    number_value = models.PositiveIntegerField("Número")
    reserved_until = models.DateTimeField("Reservado até", null=True, blank=True)
    sold_to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raffle_numbers",
        verbose_name="Comprador",
    )

    class Meta:
        db_table = "pss_raffle_number"
        verbose_name = "Número de Rifa"
        verbose_name_plural = "Números de Rifa"
        constraints = [
            models.UniqueConstraint(fields=["raffle", "number_value"], name="uq_raffle_number_unique")
        ]

    def __str__(self):
        try:
            return f"{self.raffle.title} - {self.raffle.format_number(self.number_value)}"
        except Exception:
            return f"{self.raffle.title} - {self.number_value}"
