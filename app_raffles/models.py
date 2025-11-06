# app_raffles/models.py
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Lottery(models.Model):
    """Representa um conjunto de rifas agrupadas sob um mesmo evento."""
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    class Meta:
        db_table = "pss_lottery"
        verbose_name = "Loteria"
        verbose_name_plural = "Loterias"

    def __str__(self):
        return self.name


class Raffle(models.Model):
    """Rifa vinculada a uma loteria, com faixa de números e preço dos bilhetes."""

    STATUS_CHOICES = [
        ("DRAFT", "Rascunho"),
        ("ACTIVE", "Ativa"),
        ("CLOSED", "Encerrada"),
    ]

    lottery = models.ForeignKey(
        Lottery,
        on_delete=models.CASCADE,
        related_name="raffles",
        null=True,
        blank=True,
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="DRAFT")
    number_min = models.PositiveIntegerField(default=0)
    number_max = models.PositiveIntegerField()
    ticket_price_cents = models.PositiveIntegerField()
    max_tickets_per_user = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pss_raffle"
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"

    def __str__(self):
        return self.title

    # ======= Geração existente por faixa (min..max) =======
    def generate_numbers(self):
        """Gera bilhetes disponíveis (números) dentro da faixa configurada."""
        numbers = [
            RaffleNumber(raffle=self, number_value=i)
            for i in range(self.number_min, self.number_max + 1)
        ]
        # idempotente: ignora já existentes pela unique (raffle, number_value)
        created = RaffleNumber.objects.bulk_create(numbers, ignore_conflicts=True)
        # retorna quantos tentamos gerar (coerente com comportamento anterior)
        return len(numbers)

    # ======= NOVO: geração por quantidade de dígitos =======
    def generate_numbers_by_digits(self, digits: int, batch_size: int = 10000) -> int:
        """
        Gera todos os números possíveis com 'digits' dígitos.
        - Valida 1..9 dígitos (mensagem clara se fora disso).
        - Idempotente: evita duplicidade pela UniqueConstraint (raffle, number_value).
        - Em lotes para memória/desempenho.
        Retorna o TOTAL esperado (10^digits).
        """
        if digits is None:
            raise ValidationError("O campo 'digits' é obrigatório.")
        if not (1 <= digits <= 9):
            raise ValidationError("O campo 'digits' deve estar entre 1 e 9.")

        start = 0
        end = (10 ** digits) - 1
        total = end - start + 1

        # Geração em lotes, idempotente por ignore_conflicts=True
        current = start
        while current <= end:
            to = min(current + batch_size - 1, end)
            chunk = [
                RaffleNumber(raffle=self, number_value=i)
                for i in range(current, to + 1)
            ]
            RaffleNumber.objects.bulk_create(chunk, ignore_conflicts=True)
            current = to + 1

        # Para 5 dígitos, gera 100.000 números (0..99999) sem duplicidade
        return total


class RaffleNumber(models.Model):
    """Bilhete individual pertencente a uma rifa."""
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
            models.UniqueConstraint(
                fields=["raffle", "number_value"],
                name="uq_rn_raffle_val"
            )
        ]
        indexes = [
            models.Index(fields=["reserved_until"], name="ix_rn_res_until"),
            models.Index(fields=["sold_to_user"], name="ix_rn_sold_user"),
        ]

    def __str__(self):
        return f"{self.raffle.title} - {self.number_value}"


class Order(models.Model):
    """Pedido de compra de bilhetes por um usuário."""
    STATUS_CHOICES = [
        ("PENDING", "Pendente"),
        ("PAID", "Pago"),
        ("EXPIRED", "Expirado"),
        ("CANCELED", "Cancelado"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "pss_order"
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        indexes = [
            models.Index(fields=["user"], name="ix_order_user"),
            models.Index(fields=["status"], name="ix_order_status"),
            models.Index(fields=["expires_at"], name="ix_order_exp"),
        ]

    def __str__(self):
        return f"Pedido {self.id} - {self.user}"


class OrderItem(models.Model):
    """Itens (bilhetes) vinculados a um pedido."""
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    raffle_number = models.ForeignKey(
        RaffleNumber,
        on_delete=models.PROTECT,
        related_name="order_items",
    )

    class Meta:
        db_table = "pss_order_item"
        verbose_name = "Item de Pedido"
        verbose_name_plural = "Itens de Pedido"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "raffle_number"],
                name="uq_oi_order_rn"
            )
        ]

    def __str__(self):
        return f"Item {self.id} - Pedido {self.order.id}"


class Payment(models.Model):
    """Pagamentos associados a pedidos."""
    PROVIDER_CHOICES = [
        ("PIX", "Pix"),
        ("CARD", "Cartão"),
    ]

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name="payment",
    )
    provider = models.CharField(max_length=10, choices=PROVIDER_CHOICES)
    provider_txid = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        unique=True,
    )
    amount_cents = models.PositiveIntegerField()
    paid_at = models.DateTimeField(null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "pss_payment"
        verbose_name = "Pagamento"
        verbose_name_plural = "Pagamentos"
        indexes = [
            models.Index(fields=["order"], name="ix_pay_order"),
        ]

    def __str__(self):
        return f"Pagamento {self.id} - Pedido {self.order_id}"
