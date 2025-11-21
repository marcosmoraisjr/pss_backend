# app_raffles/models.py
import os
import secrets
from decimal import Decimal
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from PIL import Image, ImageOps

# ====================================================================
# FUNÇÕES PARA UPLOAD CUSTOMIZADO
# ====================================================================

def get_raffle_image_path(instance, filename, image_num):
    """
    Gera o caminho de upload: raffles/{pk_or_date}/imagem{numero}.png
    Usa o PK da rifa para criar uma pasta por objeto; se ainda não houver PK,
    usa ano/mes como pasta temporária para evitar colisões.
    """
    pk_folder = str(instance.pk) if getattr(instance, "pk", None) else timezone.now().strftime("%Y/%m")
    new_filename = f"imagem{image_num}.png"
    return os.path.join(f"raffles/{pk_folder}", new_filename)


def raffle_image_1_path(instance, filename):
    return get_raffle_image_path(instance, filename, 1)


def raffle_image_2_path(instance, filename):
    return get_raffle_image_path(instance, filename, 2)


def raffle_image_3_path(instance, filename):
    return get_raffle_image_path(instance, filename, 3)


def raffle_image_4_path(instance, filename):
    return get_raffle_image_path(instance, filename, 4)


def raffle_image_5_path(instance, filename):
    return get_raffle_image_path(instance, filename, 5)


# ====================================================================

class Raffle(models.Model):
    """
    Modelo principal da Rifa.
    """

    class Status(models.TextChoices):
        ATIVA = "ACTIVE", "Ativa"
        ENCERRADA = "CLOSED", "Encerrada"
        SORTEADA = "DRAWN", "Sorteada"
        CANCELADA = "CANCELADA", "Cancelada"

    class Category(models.TextChoices):
        ELETRONICOS = "ELETRONICS", "Eletrônicos"
        AUTOMOVEIS = "AUTOMOBILES", "Automóveis"
        MOTOS = "MOTORCYCLES", "Motos"
        OUTROS = "OTHER", "Outros"

    # Quem criou
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="raffles_created",
        verbose_name="Criado por",
    )

    # Produto / dados
    title = models.CharField("Título", default="ESCREVA O TÍTULO DA RIFA", max_length=150)
    description = models.TextField(
        "Descrição",
        default="""PREENCHA OS DADOS ABAIXO:

🎁 DETALHES DO PRÊMIO:
- MODELO: Honda Civic 2022
- COR: Azul Metálico
- MOTOR: 2.0 Flex, câmbio CVT
- OBSERVAÇÕES: multimídia touchscreen, câmera de ré, ar digital, rodas aro 17, bancos em couro
- QUILOMETRAGEM: ZERO KM
- DOCUMENTAÇÃO: 100% regularizada

✅ TRANSPARENCIA E GARANTIA:
- Todos os participantes receberão confirmação por e-mail/WhatsApp.
- O sorteio será é realizado pela loteria federal.
- O vencedor será anunciado publicamente.

🍀 GARANTA JÁ SEUS NÚMEROS!
- Fale agora pelo WhatsApp: https://wa.me/557399509401?text=Quero%20participar%20da%20rifa%20do%20Civic%20azul%20met%C3%A1lico!
"""
    )

    category = models.CharField("Categoria", max_length=20, choices=Category.choices, default=Category.OUTROS)

    # Imagens opcionais
    image_1 = models.ImageField("Imagem 1", upload_to=raffle_image_1_path, null=True, blank=True)
    image_2 = models.ImageField("Imagem 2", upload_to=raffle_image_2_path, null=True, blank=True)
    image_3 = models.ImageField("Imagem 3", upload_to=raffle_image_3_path, null=True, blank=True)
    image_4 = models.ImageField("Imagem 4", upload_to=raffle_image_4_path, null=True, blank=True)
    image_5 = models.ImageField("Imagem 5", upload_to=raffle_image_5_path, null=True, blank=True)

    # Regras
    digits = models.PositiveSmallIntegerField(
        "Quantidade de dígitos",
        help_text="Número de dígitos do bilhete (1 a 9).",
        null=True,
        blank=True,  # agora opcional; inferido do number_max se não presente
    )
    number_min = models.PositiveIntegerField("Bilhete mínimo", default=0)
    number_max = models.PositiveIntegerField("Bilhete máximo")

    ticket_price = models.DecimalField(
        "Preço do bilhete (R$)",
        max_digits=10,
        decimal_places=2,
        help_text="Informe o preço no formato brasileiro, ex.: 1,50"
    )

    max_tickets_per_user = models.PositiveIntegerField(
        "Máximo de bilhetes por usuário",
        null=True, blank=True,
        help_text="Limite opcional de bilhetes por usuário."
    )

    # Valor total arrecadado
    total_revenue = models.DecimalField(
        "Total arrecadado (R$)",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    # Datas e status
    start_date = models.DateTimeField("Início", null=True, blank=True)  # opcional para testes; preenchido em clean()
    end_date = models.DateTimeField("Fim", null=True, blank=True)      # opcional para testes; preenchido em clean()
    status = models.CharField("Status", max_length=10, choices=Status.choices, default=Status.ATIVA)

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
        db_table = "app_raffles_raffle"
        verbose_name = "Rifa"
        verbose_name_plural = "Rifas"

    def __str__(self):
        return self.title

    # ======= Validações =======
    def clean(self):
        super().clean()

        if self.number_min is None:
            self.number_min = 0
        if self.number_max is None:
            raise ValidationError({"number_max": "Informe o número máximo de bilhetes."})
        if self.number_min > self.number_max:
            raise ValidationError({"number_max": "O número máximo de bilhetes deve ser maior ou igual ao mínimo."})

        # Ajusta digits automaticamente com base no número máximo se não informado
        try:
            max_len = len(str(int(self.number_max)))
            if self.digits is None or self.digits != max_len:
                self.digits = max_len
        except Exception:
            if self.digits is None:
                self.digits = 4

        # Preenche datas ausentes em vez de falhar — facilita criação em testes e UI
        if not self.start_date:
            self.start_date = timezone.now()
        if not self.end_date:
            self.end_date = self.start_date + timezone.timedelta(days=7)

        if self.end_date <= self.start_date:
            raise ValidationError({"end_date": "A data de encerramento deve ser posterior à de início."})

        if self.winner_number is not None:
            if not (self.number_min <= self.winner_number <= self.number_max):
                raise ValidationError({
                    "winner_number": f"O número vencedor deve estar entre {self.number_min} e {self.number_max}."
                })

    # ======= Salvamento =======
    def save(self, *args, **kwargs):
        # valida antes de salvar
        self.full_clean()
        super().save(*args, **kwargs)
        # redimensiona imagens após salvar (se houver)
        self._resize_all_images()
        # sincroniza números somente se não cancelada
        if self.status != self.Status.CANCELADA:
            self.sync_numbers_to_range()

    def _resize_all_images(self):
        for field_name in ("image_1", "image_2", "image_3", "image_4", "image_5"):
            field_file = getattr(self, field_name, None)
            if field_file and getattr(field_file, "path", None):
                try:
                    self._resize_one_image(field_file.path, (800, 600))
                except Exception:
                    # se qualquer imagem falhar, continua sem interromper
                    continue

    @staticmethod
    def _resize_one_image(path: str, frame_size: tuple[int, int]):
        try:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img)
                img.thumbnail(frame_size, Image.Resampling.LANCZOS)
                save_kwargs = {"optimize": True}
                fmt = img.format.upper() if getattr(img, "format", None) else None
                if fmt in ("JPEG", "JPG"):
                    save_kwargs["quality"] = 85
                img.save(path, **save_kwargs)
        except Exception:
            # Não propagar erro de imagem
            pass

    # Formatação de números
    def digits_zero_format(self) -> str:
        d = int(self.digits or len(str(int(self.number_max)))) if self.number_max else int(self.digits or 4)
        return f"{{:0{d}d}}"

    def format_number(self, n: int) -> str:
        return self.digits_zero_format().format(n)

    # Geração / sincronização de números
    def generate_numbers_by_digits(self, batch_size: int = 10000) -> int:
        """
        Cria RaffleNumber em blocos para cobrir a faixa [number_min .. number_max].
        Retorna total previsto de números.
        """
        from .models import RaffleNumber  # import local para evitar referência circular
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
        - Remove números FORA DA FAIXA que estejam livres (sem comprador e sem reserva ativa).
        Não remove vendidos nem reservados. Ignora rifas canceladas.
        """
        from .models import RaffleNumber
        if self.status == self.Status.CANCELADA:
            return
        self.generate_numbers_by_digits()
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


# ====================================================================
# RaffleNumber
# ====================================================================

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
        db_table = "app_raffles_rafflenumber"
        verbose_name = "Número por Rifa"
        verbose_name_plural = "Números por Rifa"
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
        return bool(self.reserved_until and self.reserved_until > timezone.now())

    @property
    def is_sold(self) -> bool:
        return self.sold_to_user_id is not None

    @property
    def is_free(self) -> bool:
        return not self.is_sold and not self.is_reserved

    # ============================
    # Atualização automática do total arrecadado na Raffle
    # ============================
    def save(self, *args, **kwargs):
        """
        Detecta transições no campo sold_to_user:
         - None -> user_id  : incrementa total_revenue do raffle pelo ticket_price
         - user_id -> None  : decrementa total_revenue do raffle pelo ticket_price
        Usa select_for_update() dentro de transaction.atomic() para evitar race-conditions.
        """
        previous_sold_id = None
        if self.pk:
            try:
                previous_sold_id = RaffleNumber.objects.filter(pk=self.pk).values_list('sold_to_user_id', flat=True).first()
            except Exception:
                previous_sold_id = None

        super().save(*args, **kwargs)

        current_sold_id = self.sold_to_user_id

        # Se houve transição de não vendido -> vendido
        if previous_sold_id in (None, "") and current_sold_id not in (None, ""):
            try:
                with transaction.atomic():
                    raffle = Raffle.objects.select_for_update().get(pk=self.raffle_id)
                    ticket_price = raffle.ticket_price or Decimal("0.00")
                    current_total = raffle.total_revenue or Decimal("0.00")
                    raffle.total_revenue = (Decimal(current_total) + Decimal(ticket_price)).quantize(Decimal("0.01"))
                    raffle.save(update_fields=["total_revenue"])
            except Exception:
                # Não propagar erro para não quebrar fluxo de criação/atualização do número
                pass

        # Se houve transição de vendido -> não vendido (ex.: cancelar venda)
        elif previous_sold_id not in (None, "") and current_sold_id in (None, ""):
            try:
                with transaction.atomic():
                    raffle = Raffle.objects.select_for_update().get(pk=self.raffle_id)
                    ticket_price = raffle.ticket_price or Decimal("0.00")
                    current_total = raffle.total_revenue or Decimal("0.00")
                    new_total = Decimal(current_total) - Decimal(ticket_price)
                    if new_total < Decimal("0.00"):
                        new_total = Decimal("0.00")
                    raffle.total_revenue = new_total.quantize(Decimal("0.01"))
                    raffle.save(update_fields=["total_revenue"])
            except Exception:
                pass

    def delete(self, *args, **kwargs):
        """
        Ao deletar um número que esteja vendido, decrementa-se o total arrecadado.
        """
        was_sold = self.sold_to_user_id not in (None, "")
        raffle_id = self.raffle_id
        ticket_price = None
        # captura ticket_price antes de deletar
        try:
            ticket_price = self.raffle.ticket_price if hasattr(self, "raffle") and self.raffle else None
        except Exception:
            ticket_price = None

        super().delete(*args, **kwargs)

        if was_sold:
            try:
                with transaction.atomic():
                    raffle = Raffle.objects.select_for_update().get(pk=raffle_id)
                    tp = ticket_price or (raffle.ticket_price if raffle else Decimal("0.00"))
                    current_total = raffle.total_revenue or Decimal("0.00")
                    new_total = Decimal(current_total) - Decimal(tp)
                    if new_total < Decimal("0.00"):
                        new_total = Decimal("0.00")
                    raffle.total_revenue = new_total.quantize(Decimal("0.01"))
                    raffle.save(update_fields=["total_revenue"])
            except Exception:
                pass


# ====================================================================
# RaffleSellerLink (SEM max_uses)
# ====================================================================

class RaffleSellerLink(models.Model):
    """
    Link único para um vendedor divulgar a rifa.
    Implementação compatível com o admin.py existente, sem campos extras que exijam migração.
    """
    raffle = models.ForeignKey(
        Raffle, on_delete=models.CASCADE, related_name="seller_links", verbose_name="Rifa"
    )
    seller_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="raffle_seller_links",
        verbose_name="Vendedor",
    )

    code = models.SlugField("Código do link", max_length=24, blank=True)

    commission_percent = models.DecimalField(
        "Comissão (%)", max_digits=5, decimal_places=2, null=True, blank=True,
        help_text="Percentual sobre vendas atribuídas a este link."
    )

    is_active = models.BooleanField("Ativo", default=True)
    expires_at = models.DateTimeField("Expira em", null=True, blank=True)

    attributed_orders = models.PositiveIntegerField("Pedidos atribuídos", default=0)

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        db_table = "app_raffles_rafflesellerlink"
        verbose_name = "Link de Vendedor"
        verbose_name_plural = "Links de Vendedor"
        constraints = [
            models.UniqueConstraint(fields=["raffle", "code"], name="uq_raffle_seller_code_per_raffle"),
        ]
        indexes = [
            models.Index(fields=["raffle", "code"]),
            models.Index(fields=["is_active"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        user = self.seller_user
        seller_display = (user.get_full_name() or user.username) if user else "Vendedor"
        return f"{seller_display} [{self.code}] - {self.raffle.title}"

    def clean(self):
        super().clean()
        # Mantém a exigência de seller_user conforme versão original
        if not self.seller_user:
            raise ValidationError({"seller_user": "Associe um usuário vendedor."})
        if self.commission_percent is not None:
            if self.commission_percent < 0 or self.commission_percent > 100:
                raise ValidationError({"commission_percent": "A comissão deve estar entre 0 e 100."})
        if self.expires_at and self.expires_at <= timezone.now():
            raise ValidationError({"expires_at": "A data de expiração deve ser futura."})
        if not self.code:
            self.code = self._generate_code()

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self._generate_code()
        self.full_clean()
        return super().save(*args, **kwargs)

    def _generate_code(self, size: int = 8) -> str:
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
        for _ in range(10):
            token = "".join(secrets.choice(alphabet) for _ in range(size))
            if not RaffleSellerLink.objects.filter(raffle=self.raffle, code=token).exists():
                return token
        return "".join(secrets.choice(alphabet) for _ in range(size + 4))

    @property
    def is_expired(self) -> bool:
        return bool(self.expires_at and self.expires_at <= timezone.now())

    @property
    def can_use(self) -> bool:
        # Lógica simples e compatível: ativo e não expirado
        return self.is_active and not self.is_expired

    def get_public_url(self, request=None, base_url: str | None = None) -> str:
        """
        Retorna a URL pública da rifa com o código do vendedor incluído como parâmetro.
        """
        if base_url:
            base = base_url
        elif request:
            scheme = request.scheme
            host = request.get_host()
            path = self.raffle.get_absolute_url() if hasattr(self.raffle, "get_absolute_url") else f"/raffles/{self.raffle.pk}/"
            base = f"{scheme}://{host}{path}"
        else:
            if hasattr(self.raffle, "get_public_base_url"):
                base = self.raffle.get_public_base_url()
            else:
                base = f"/raffles/{self.raffle.pk}/"

        params = {"seller": self.code}
        sep = "&" if "?" in base else "?"
        return f"{base}{sep}{urlencode(params)}"
