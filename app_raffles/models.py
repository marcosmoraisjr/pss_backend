from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Lottery(models.Model):
    """
    Representa uma campanha que agrupa rifas.
    Exemplo: 'Campanha de Natal', 'Ação Solidária 2025'.
    """
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    # Agora obrigatório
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

    # Relações
    lottery = models.ForeignKey(
        "Lottery",
        on_delete=models.CASCADE,
        related_name="raffles",
        null=True,
        blank=True,
    )
    # Agora obrigatório (sem null/blank)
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

    # Imagens (1 obrigatória)
    image_1 = models.ImageField(upload_to="raffles/%Y/%m/", null=False, blank=False)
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

    def clean(self):
        super().clean()

        if not self.image_1:
            raise ValidationError({"image_1": "Pelo menos uma imagem é obrigatória."})

        if self.digits is None or not (1 <= int(self.digits) <= 9):
            raise ValidationError({"digits": "O campo 'digits' deve estar entre 1 e 9."})

        self.number_min = 0
        self.number_max = (10 ** int(self.digits)) - 1

        if self.end_date <= self.start_date:
            raise ValidationError({"end_date": "A data de encerramento deve ser posterior à de início."})

        if self.winner_number is not None:
            if not (self.number_min <= self.winner_number <= self.number_max):
                raise ValidationError({
                    "winner_number": f"O número vencedor deve estar entre {self.number_min} e {self.number_max}."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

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
