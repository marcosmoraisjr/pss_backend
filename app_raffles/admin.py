from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils import timezone
from django.db import transaction, models
from django import forms
from .models import Raffle, RaffleNumber


class RaffleAdminForm(forms.ModelForm):
    class Meta:
        model = Raffle
        fields = "__all__"

    def clean_ticket_price_cents(self):
        raw = self.cleaned_data.get("ticket_price_cents")
        if isinstance(raw, str):
            val = raw.replace(",", ".").strip()
            try:
                return int(round(float(val) * 100))
            except ValueError:
                raise forms.ValidationError("Informe um número válido (ex.: 1.50 para R$ 1,50).")
        return raw


@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    form = RaffleAdminForm

    # ==== ORDEM DO GRID: STATUS primeiro ====
    list_display = (
        "status_badge",   # <- primeiro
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

    readonly_fields = (
        "created_by",
        "created_at",
        "updated_at",
        "preview_imagem_1",
    )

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
            "fields": (
                "digits", "number_min", "number_max",
                "ticket_price_cents", "max_tickets_per_user",
            )
        }),
        ("Datas e Status", {"fields": ("start_date", "end_date", "status")}),
        ("Resultado", {"fields": ("winner_number", "winner_user")}),
        ("Controle", {"fields": ("created_by", "created_at", "updated_at")}),
    )

    actions = ["gerar_bilhetes_por_digitos"]

    # ====== Colunas personalizadas e ordenáveis ======
    def categoria_pt(self, obj):
        return obj.get_category_display()
    categoria_pt.short_description = "Categoria"
    categoria_pt.admin_order_field = "category"

    def preco_bilhete_pt(self, obj):
        return f"R$ {obj.ticket_price_cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    preco_bilhete_pt.short_description = "Preço do bilhete"
    preco_bilhete_pt.admin_order_field = "ticket_price_cents"

    def status_badge(self, obj: Raffle):
        """
        Badge colorido para o status da rifa:
        - ATIVA      -> verde
        - ENCERRADA  -> âmbar
        - SORTEADA   -> azul
        - CANCELADA  -> cinza
        """
        mapping = {
            Raffle.Status.ATIVA: ("#22c55e", "Ativa"),
            Raffle.Status.ENCERRADA: ("#f59e0b", "Encerrada"),
            Raffle.Status.SORTEADA: ("#3b82f6", "Sorteada"),
            Raffle.Status.CANCELADA: ("#6b7280", "Cancelada"),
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
        # Só sincroniza se não estiver cancelada
        if obj.status != Raffle.Status.CANCELADA:
            obj.sync_numbers_to_range()
            self.message_user(
                request,
                "Faixa de números sincronizada (criação dos faltantes e limpeza dos fora da faixa — apenas livres).",
                level=messages.SUCCESS,
            )
        else:
            self.message_user(
                request,
                "Rifa cancelada: sincronização de números ignorada.",
                level=messages.WARNING,
            )

    def gerar_bilhetes_por_digitos(self, request, queryset):
        total_geral = 0
        with transaction.atomic():
            for raffle in queryset.exclude(status=Raffle.Status.CANCELADA):
                raffle.sync_numbers_to_range()
                total_geral += raffle.number_max - raffle.number_min + 1
        msg = f"Bilhetes sincronizados (rifas ativas/encerradas/sorteadas). Total de intervalos processados: {total_geral}."
        if queryset.filter(status=Raffle.Status.CANCELADA).exists():
            msg += " Rifas canceladas foram ignoradas."
        self.message_user(request, msg, level=messages.SUCCESS)
    gerar_bilhetes_por_digitos.short_description = "Gerar/sincronizar bilhetes com a faixa"


# =========================
#  LISTA NÚMEROS DE RIFA
# =========================

class StatusFilter(admin.SimpleListFilter):
    title = "Status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return (
            ("free", "Livres"),
            ("reserved", "No carrinho"),
            ("sold", "Vendidos"),
        )

    def queryset(self, request, queryset):
        now = timezone.now()
        val = self.value()
        if val == "free":
            return queryset.filter(
                sold_to_user__isnull=True
            ).filter(
                models.Q(reserved_until__isnull=True) | models.Q(reserved_until__lte=now)
            )
        if val == "reserved":
            return queryset.filter(
                sold_to_user__isnull=True, reserved_until__gt=now
            )
        if val == "sold":
            return queryset.filter(sold_to_user__isnull=False)
        return queryset


@admin.register(RaffleNumber)
class RaffleNumberAdmin(admin.ModelAdmin):
    """
    Admin de Números de Rifa com filtros avançados e busca combinada.
    """
    list_display = (
        "id",
        "numero_formatado",
        "raffle",
        "status_badge",
        "reserved_until",
        "sold_to_user",
    )
    list_display_links = ("id", "numero_formatado")

    # 🔍 Busca textual (número, rifa, comprador, vendedor)
    search_fields = (
        "number_value",
        "raffle__title",
        "sold_to_user__username",
        "sold_to_user__first_name",
        "sold_to_user__last_name",
        "raffle__created_by__username",
        "raffle__created_by__first_name",
        "raffle__created_by__last_name",
    )

    # 🎛 Filtros laterais: Rifa, Status, Data de reserva, Comprador, Vendedor
    list_filter = (
        "raffle",
        StatusFilter,
        ("reserved_until", admin.DateFieldListFilter),
        ("sold_to_user", admin.RelatedOnlyFieldListFilter),
        ("raffle__created_by", admin.RelatedOnlyFieldListFilter),
    )

    list_select_related = ("raffle", "raffle__created_by", "sold_to_user")
    ordering = ("raffle", "number_value")
    raw_id_fields = ("raffle", "sold_to_user")

    # ============ Métodos de exibição ============
    def numero_formatado(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
    numero_formatado.short_description = "Número"
    numero_formatado.admin_order_field = "number_value"

    def status_badge(self, obj):
        # Verde = livre, Vermelho = reservado, Azul = vendido
        if obj.is_sold:
            color, label = "#3b82f6", "Vendido"     # azul
        elif obj.is_reserved:
            color, label = "#ef4444", "No carrinho" # vermelho
        else:
            color, label = "#22c55e", "Livre"       # verde
        return format_html(
            '<span style="display:inline-block;padding:2px 8px;border-radius:12px;'
            'background:{};color:#fff;font-weight:600;">{}</span>',
            color, label
        )
    status_badge.short_description = "Status"

    def changelist_view(self, request, extra_context=None):
        legenda = mark_safe(
            '<div style="margin:12px 0;padding:8px 12px;border-radius:8px;'
            'background:#f6f8fa;">'
            '<strong>Legenda:</strong> '
            '<span style="background:#22c55e;color:#fff;border-radius:10px;padding:2px 8px;margin-left:6px;">Livre</span> '
            '<span style="background:#ef4444;color:#fff;border-radius:10px;padding:2px 8px;margin-left:6px;">No carrinho</span> '
            '<span style="background:#3b82f6;color:#fff;border-radius:10px;padding:2px 8px;margin-left:6px;">Vendido</span>'
            '</div>'
        )
        self.message_user(request, legenda, level=messages.INFO)
        return super().changelist_view(request, extra_context=extra_context)
