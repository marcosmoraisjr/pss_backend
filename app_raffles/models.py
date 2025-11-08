from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from PIL import Image, ImageOps


class Raffle(models.Model):
    """
    Item rifado com imagens, regras e status.
    """

    class Status(models.TextChoices):
        ATIVA = "ACTIVE", "Ativa"               # A rifa está aberta para compra de bilhetes.
        ENCERRADA = "CLOSED", "Encerrada"       # A rifa foi encerrada (fim do prazo ou manualmente), mas o sorteio ainda não ocorreu.
        SORTEADA = "DRAWN", "Sorteada"          # A rifa foi sorteada e há um vencedor definido.
        CANCELADA = "CANCELLED", "Cancelada"    # Esta rifa foi cancelada e não terá sorteio.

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

    # Produto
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

    # Regras
    digits = models.PositiveSmallIntegerField(
        "Quantidade de dígitos", help_text="Número de dígitos do bilhete (1 a 9)."
    )
    number_min = models.PositiveIntegerField("Número mínimo", default=0)
    number_max = models.PositiveIntegerField("Número máximo")
    ticket_price_cents = models.PositiveIntegerField(
        "Preço do bilhete (centavos)", help_text="Ex.: 1000 = R$10,00."
    )
    max_tickets_per_user = models.PositiveIntegerField(
        "Máximo de bilhetes por usuário",
        null=True, blank=True,
        help_text="Limite opcional de bilhetes por usuário."
    )

    # Datas e status
    start_date = models.DateTimeField("Início")
    end_date = models.DateTimeField("Fim")
    status = models.CharField(
        "Status", max_length=10, choices=Status.choices, default=Status.ATIVA
    )

    # Resultado
    winner_number = models.PositiveIntegerField("Número vencedor", null=True, blank=True)
    winner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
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

        # Coerência do range
        if self.number_min is None:
            self.number_min = 0
        if self.number_max is None:
            raise ValidationError({"number_max": "Informe o número máximo."})
        if self.number_min > self.number_max:
            raise ValidationError({"number_max": "O número máximo deve ser maior ou igual ao mínimo."})

        # Ajuste de digits pelo tamanho do máximo
        max_len = len(str(int(self.number_max)))
        if self.digits is None or self.digits != max_len:
            self.digits = max_len
        if not (1 <= int(self.digits) <= 9):
            raise ValidationError({"digits": "A quantidade de dígitos deve estar entre 1 e 9."})

        # Datas
        if not self.start_date:
            raise ValidationError({"start_date": "Informe a data de início."})
        if not self.end_date:
            raise ValidationError({"end_date": "Informe a data de encerramento."})
        if self.end_date <= self.start_date:
            raise ValidationError({"end_date": "A data de encerramento deve ser posterior à de início."})

        # Número vencedor, se houver, precisa estar no range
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

        # Não sincroniza números para rifas canceladas
        if self.status != self.Status.CANCELADA:
            self.sync_numbers_to_range()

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

    # Formatação
    def digits_zero_format(self) -> str:
        return f"{{:0{self.digits}d}}"

    def format_number(self, n: int) -> str:
        return self.digits_zero_format().format(n)

    # Geração/sincronização
    def generate_numbers_by_digits(self, batch_size: int = 10000) -> int:
        """
        Gera todos os bilhetes possíveis com base no intervalo atual.
        """
        from .models import RaffleNumber
        start, end = int(self.number_min), int(self.number_max)
        total = end - start + 1

        current = start
        while current <= end:
            to = min(current + batch_size - 1, end)
            chunk = [RaffleNumber(raffle=self, number_value=i) for i in range(current, to + 1)]
            RaffleNumber.objects.bulk_create(chunk, ignore_conflicts=True)
            current = to + 1
        return total

    def sync_numbers_to_range(self):
        """
        - Cria números que faltarem dentro da faixa [min..max];
        - Remove NÚMEROS FORA DA FAIXA que estejam livres (sem comprador e sem reserva ativa).
        Não remove vendidos nem reservados.
        """
        from .models import RaffleNumber
        if self.status == self.Status.CANCELADA:
            return  # não sincroniza rifas canceladas

        # Cria os que faltam
        self.generate_numbers_by_digits()

        # Remove fora do intervalo apenas se livres
        now = timezone.now()
        RaffleNumber.objects.filter(
            raffle=self
        ).exclude(
            number_value__gte=self.number_min, number_value__lte=self.number_max
        ).filter(
            sold_to_user__isnull=True
        ).filter(
            models.Q(reserved_until__isnull=True) | models.Q(reserved_until__lte=now)
        ).delete()


class RaffleNumber(models.Model):
    raffle = models.ForeignKey(
        Raffle, on_delete=models.CASCADE, related_name="numbers", verbose_name="Rifa"
    )
    number_value = models.PositiveIntegerField("Número")
    reserved_until = models.DateTimeField("Reservado até", null=True, blank=True)
    sold_to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="raffle_numbers",
        verbose_name="Comprador",
    )

    class Meta:
        db_table = "pss_raffle_number"
        verbose_name = "Número por Rifa"
        verbose_name_plural = "Números de Rifa"
        constraints = [
            models.UniqueConstraint(fields=["raffle", "number_value"], name="uq_raffle_number_unique")
        ]

    def __str__(self):
        try:
            return f"{self.raffle.title} - {self.raffle.format_number(self.number_value)}"
        except Exception:
            return f"{self.raffle.title} - {self.number_value}"

    @property
    def is_reserved(self) -> bool:
        return self.reserved_until and self.reserved_until > timezone.now()

    @property
    def is_sold(self) -> bool:
        return self.sold_to_user_id is not None

    @property
    def is_free(self) -> bool:
        return not self.is_sold and not self.is_reserved
