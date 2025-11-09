# app_raffles/admin.py
from django.contrib import admin, messages
from django.utils.html import format_html
from django.db import transaction, models
from django import forms
import re
from decimal import Decimal, InvalidOperation

from .models import Raffle, RaffleNumber

RaffleNumber._meta.verbose_name = "Número por Rifa"
RaffleNumber._meta.verbose_name_plural = "Números por Rifa"

# ---- Helpers de parse --------------------------------------------------------
def _parse_int(raw, *, allow_blank=False):
    """Converte entradas com . , espaço etc. em int (ex.: '99.999' -> 99999)."""
    if raw in (None, ""):
        if allow_blank:
            return None
        raise forms.ValidationError("Informe um número inteiro.")
    s = str(raw).strip()
    # remove tudo que não é dígito
    s = re.sub(r"[^0-9]", "", s)
    if s == "":
        if allow_blank:
            return None
        raise forms.ValidationError("Informe um número inteiro.")
    try:
        return int(s)
    except ValueError:
        raise forms.ValidationError("Informe um número inteiro.")

def _parse_brl_decimal(raw):
    """
    Converte entradas com vírgula/ponto e separadores de milhar para Decimal.
    Aceita: 1,52 | 1.52 | 1.000,50 | R$ 15,00
    """
    if raw in (None, ""):
        return None
    if isinstance(raw, (float, Decimal, int)):
        return Decimal(str(raw))

    s = str(raw).strip().replace("R$", "").strip()
    s = s.replace(".", "")      # remove milhar
    s = s.replace(",", ".")     # vírgula decimal -> ponto
    s = re.sub(r"[^0-9.]", "", s)
    if s.count(".") > 1 or s in ("", "."):
        raise InvalidOperation("Formato inválido")
    return Decimal(s)

# ---- Form do Admin -----------------------------------------------------------
class RaffleAdminForm(forms.ModelForm):
    # Campos numéricos como texto para evitar "Informe um número." precoce
    digits = forms.CharField(
        required=True,
        label="Quantidade de dígitos",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    number_min = forms.CharField(
        required=True,
        label="Número mínimo",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    number_max = forms.CharField(
        required=True,
        label="Número máximo",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )
    max_tickets_per_user = forms.CharField(
        required=False,
        label="Máximo de bilhetes por usuário",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off"})
    )

    # Preço do bilhete como texto + parser BR
    ticket_price = forms.CharField(
        required=True,
        label="Preço do bilhete (R$)",
        help_text="Informe o preço no formato brasileiro, ex.: 1,50",
        widget=forms.TextInput(attrs={
            "placeholder": "1,50",
            "inputmode": "decimal",
            "autocomplete": "off",
            "style": "max-width: 320px;",
        }),
    )

    class Meta:
        model = Raffle
        fields = "__all__"

    # ---- cleans específicos (parse -> valor nativo) ----
    def clean_digits(self):
        val = _parse_int(self.cleaned_data.get("digits"))
        if val < 1 or val > 9:
            raise forms.ValidationError("Os dígitos devem estar entre 1 e 9.")
        return val

    def clean_number_min(self):
        return _parse_int(self.cleaned_data.get("number_min"))

    def clean_number_max(self):
        return _parse_int(self.cleaned_data.get("number_max"))

    def clean_max_tickets_per_user(self):
        # Campo opcional
        val = _parse_int(self.cleaned_data.get("max_tickets_per_user"), allow_blank=True)
        if val is not None and val < 1:
            raise forms.ValidationError("Se informado, deve ser um inteiro ≥ 1.")
        return val

    def clean_ticket_price(self):
        raw = self.cleaned_data.get("ticket_price")
        try:
            val = _parse_brl_decimal(raw)
        except InvalidOperation:
            raise forms.ValidationError("Informe um valor válido. Ex.: 1,50")
        if val is None or val <= 0:
            raise forms.ValidationError("O preço deve ser maior que 0.")
        return val.quantize(Decimal("0.01"))

@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    form = RaffleAdminForm

    # Mantém TextInput para DecimalField, mas os nossos campos já são CharField
    formfield_overrides = {
        models.DecimalField: {'widget': forms.TextInput(attrs={
            'inputmode': 'decimal',
            'autocomplete': 'off',
        })}
    }

    list_display = (
        "status_badge",
        "id",
        "title",
        "categoria_pt",
        "preco_bilhete_pt",
        "inicio",
        "fim",
        "number_min",
        "number_max",
        "created_by",
        "created_at",
    )
    list_display_links = ("id", "title")
    search_fields = ("title", "description")
    list_filter = ("category", "status", "created_by")
    date_hierarchy = "start_date"
    ordering = ("-created_at",)
    readonly_fields = ("created_by", "created_at", "updated_at", "preview_imagem_1")
    raw_id_fields = ("winner_user",)

    fieldsets = (
        ("Informações da Rifa", {
            "fields": (
                "title", "description", "category",
                "image_1", "image_2", "image_3", "image_4", "image_5",
                "preview_imagem_1",
            )
        }),
        ("Regras da Rifa", {
            "fields": ("digits", "number_min", "number_max", "ticket_price", "max_tickets_per_user")
        }),
        ("Datas e Status", {"fields": ("start_date", "end_date", "status")}),
        ("Resultado", {"fields": ("winner_number", "winner_user")}),
        ("Controle", {"fields": ("created_by", "created_at", "updated_at")}),
    )

    actions = ["gerar_bilhetes_por_digitos"]

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "app_raffles/raffle_suggest.js",
            "app_raffles/raffle_price_mask.js",
        )

    def categoria_pt(self, obj):
        return obj.get_category_display()
    categoria_pt.short_description = "Categoria"
    categoria_pt.admin_order_field = "category"

    def preco_bilhete_pt(self, obj):
        try:
            val = obj.ticket_price or 0
            return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        except Exception:
            return "R$ 0,00"
    preco_bilhete_pt.short_description = "Preço do bilhete"
    preco_bilhete_pt.admin_order_field = "ticket_price"

    def status_badge(self, obj: Raffle):
        mapping = {
            Raffle.Status.ATIVA: ("#22c55e", "Ativa"),                  # rifa aberta para vendas
            Raffle.Status.ENCERRADA: ("#f59e0b", "Encerrada"),          # rifa encerrada, aguardando sorteio
            Raffle.Status.SORTEADA: ("#3b82f6", "Sorteada"),            # rifa sorteada, aguardando entrega ao vencedor
            Raffle.Status.CANCELADA: ("#6b7280", "Cancelada"),          # rifa cancelada, sem sorteio nem entrega
        }
        color, label = mapping.get(obj.status, ("#6b7280", obj.get_status_display()))
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:12px;'
            'background:{};color:#fff;font-weight:600;">{}</span>',
            color, label
        )
    status_badge.short_description = "Status"
    status_badge.admin_order_field = "status"

    def inicio(self, obj):
        return obj.start_date.strftime("%d/%m/%Y %H:%M") if obj.start_date else "-"
    inicio.short_description = "Início"
    inicio.admin_order_field = "start_date"

    def fim(self, obj):
        return obj.end_date.strftime("%d/%m/%Y %H:%M") if obj.end_date else "-"
    fim.short_description = "Fim"
    fim.admin_order_field = "end_date"

    def preview_imagem_1(self, obj):
        if obj.image_1:
            try:
                return format_html('<img src="{}" style="max-height:120px;border-radius:6px;" />', obj.image_1.url)
            except Exception:
                return "-"
        return "-"
    preview_imagem_1.short_description = "Pré-visualização"

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        if obj.status != Raffle.Status.CANCELADA:
            obj.sync_numbers_to_range()
            self.message_user(request, "Faixa de números sincronizada.", level=messages.SUCCESS)
        else:
            self.message_user(request, "Rifa cancelada: sincronização ignorada.", level=messages.WARNING)

    def gerar_bilhetes_por_digitos(self, request, queryset):
        total_geral = 0
        with transaction.atomic():
            for raffle in queryset.exclude(status=Raffle.Status.CANCELADA):
                raffle.sync_numbers_to_range()
                total_geral += raffle.number_max - raffle.number_min + 1
        msg = f"Bilhetes sincronizados. Total: {total_geral}."
        self.message_user(request, msg, level=messages.SUCCESS)
    gerar_bilhetes_por_digitos.short_description = "Gerar/sincronizar bilhetes"

@admin.register(RaffleNumber)
class RaffleNumberAdmin(admin.ModelAdmin):
    list_display = ("id", "numero_formatado", "raffle", "status_badge", "reserved_until", "sold_to_user")
    list_display_links = ("id", "numero_formatado")
    search_fields = ("number_value", "raffle__title", "sold_to_user__username")
    list_filter = ("raffle",)
    ordering = ("raffle", "number_value")
    raw_id_fields = ("raffle", "sold_to_user")

    def numero_formatado(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
    numero_formatado.short_description = "Número"

    def status_badge(self, obj):
        if obj.is_sold:
            color, label = "#3b82f6", "Vendido"
        elif obj.is_reserved:
            color, label = "#ef4444", "No carrinho"
        else:
            color, label = "#22c55e", "Livre"
        return format_html(
            '<span style="display:inline-block;padding:2px 8px;border-radius:12px;'
            'background:{};color:#fff;font-weight:600;">{}</span>',
            color, label
        )
