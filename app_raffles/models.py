from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

from PIL import Image, ImageOps  # Pillow para redimensionamento


class Lottery(models.Model):
    """
    Representa uma campanha que agrupa rifas.
    Exemplo: 'Campanha de Natal', 'Ação Solidária 2025'.
    """
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="lotteries_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pss_lottery"
        verbose_name = "Campanha"
        verbose_name_plural = "Campanhas"

    def __str__(self):
        return self.name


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
        MODA = "FASHION", "Moda"
        SERVICOS = "SERVICES", "Serviços"
        OUTROS = "OTHER", "Outros"

    # Relacionamentos
    lottery = models.ForeignKey(
        "Lottery",
        on_delete=models.CASCADE,
        related_name="raffles",
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="raffles_created",
    )

    # Dados do produto
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OUTROS,
    )

    # Imagens (todas opcionais) — serão redimensionadas para caber em 800x600
    image_1 = models.ImageField(upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_2 = models.ImageField(upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_3 = models.ImageField(upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_4 = models.ImageField(upload_to="raffles/%Y/%m/", null=True, blank=True)
    image_5 = models.ImageField(upload_to="raffles/%Y/%m/", null=True, blank=True)

    # Regras da rifa
    digits = models.PositiveSmallIntegerField(
        help_text="Quantidade de dígitos do bilhete (1 a 9)."
    )
    number_min = models.PositiveIntegerField(default=0, editable=False)
    number_max = models.PositiveIntegerField(editable=False)
    ticket_price_cents = models.PositiveIntegerField(
        help_text="Preço do bilhete em centavos (ex.: 1000 = R$10,00)."
    )
    max_tickets_per_user = models.PositiveIntegerField(
        null=True, blank=True, help_text="Limite opcional de bilhetes por usuário."
    )

    # Datas e status
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ATIVA
    )

    # Resultado
    winner_number = models.PositiveIntegerField(null=True, blank=True)
    winner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raffles_won",
    )

    # Controle
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pss_raffle"
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"

    def __str__(self):
        return self.title

    # =========================
    # Validações de domínio
    # =========================
    def clean(self):
        super().clean()

        # digits 1..9
        if self.digits is None or not (1 <= int(self.digits) <= 9):
            raise ValidationError({"digits": "O campo 'digits' deve estar entre 1 e 9."})

        # Faixa calculada automaticamente
        self.number_min = 0
        self.number_max = (10 ** int(self.digits)) - 1

        # Datas: exigir presença antes de comparar
        if self.start_date is None:
            raise ValidationError({"start_date": "Informe a data de início."})
        if self.end_date is None:
            raise ValidationError({"end_date": "Informe a data de encerramento."})
        if self.end_date <= self.start_date:
            raise ValidationError({"end_date": "A data de encerramento deve ser posterior à de início."})

        # winner_number, se informado, deve respeitar a faixa
        if self.winner_number is not None:
            if not (self.number_min <= self.winner_number <= self.number_max):
                raise ValidationError({
                    "winner_number": f"O número vencedor deve estar entre {self.number_min} e {self.number_max}."
                })

    # =========================
    # Persistência e utilidades
    # =========================
    def save(self, *args, **kwargs):
        # Valida regras e garante number_min/max consistentes
        self.full_clean()
        super().save(*args, **kwargs)

        # Após salvar, redimensiona as imagens existentes no disco
        # (sem deformar, apenas ajusta para caber em 800x600)
        self._resize_all_images()

    def _resize_all_images(self):
        for field_name in ("image_1", "image_2", "image_3", "image_4", "image_5"):
            field_file = getattr(self, field_name, None)
            if field_file and field_file.name:  # há arquivo enviado
                self._resize_one_image(field_file.path, (800, 600))

    @staticmethod
    def _resize_one_image(path: str, frame_size: tuple[int, int]):
        """
        Abre a imagem em 'path', corrige orientação EXIF e redimensiona
        para caber em 'frame_size' (largura, altura) mantendo proporção.
        Grava de volta no mesmo arquivo com otimização.
        """
        try:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img)  # corrige rotação EXIF
                # thumbnail mantém proporção e não excede frame_size
                img.thumbnail(frame_size, Image.Resampling.LANCZOS)
                # Salva no próprio arquivo; quality 85 é um bom equilíbrio
                save_kwargs = {"optimize": True}
                if img.format in ("JPEG", "JPG"):
                    save_kwargs["quality"] = 85
                img.save(path, **save_kwargs)
        except Exception:
            # Em produção, você pode registrar/logar o erro de I/O aqui.
            pass

    # Formatação de números
    def digits_zero_format(self) -> str:
        return f"{{:0{self.digits}d}}"

    def format_number(self, n: int) -> str:
        return self.digits_zero_format().format(n)

    def generate_numbers_by_digits(self, batch_size: int = 10000) -> int:
        """
        Gera todos os bilhetes possíveis com base em 'digits'.
        Respeita a constraint única (raffle, number_value) via ignore_conflicts.
        """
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
    )
    number_value = models.PositiveIntegerField()
    reserved_until = models.DateTimeField(null=True, blank=True)
    sold_to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="raffle_numbers",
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
