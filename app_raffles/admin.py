# app_raffles/admin.py
from decimal import Decimal
from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.db.models import Max
from django.forms.models import BaseInlineFormSet

from app_raffles.models import Raffle, RaffleImage, RaffleSeller
from app_raffles.forms import RaffleAdminForm


# ============================================================
# INLINE FORMSET – GERA id_code SEQUENCIAL POR RIFA (CRÍTICO)
# ============================================================
class RaffleImageInlineFormSet(BaseInlineFormSet):
    """
    Garante geração de id_code sequencial POR rifa.
    Necessário porque o Django Admin usa bulk_create().
    """

    def save_new(self, form, commit=True):
        instance = form.save(commit=False)

        if not instance.id_code:
            last_code = (
                RaffleImage.objects
                .filter(raffle=instance.raffle)
                .aggregate(max_code=Max("id_code"))
                .get("max_code") or 0
            )
            instance.id_code = last_code + 1

        if commit:
            instance.save()
        return instance


# --- ABA INLINE: Imagens do Prêmio (START) ---
class RaffleImageInline(admin.TabularInline):
    model = RaffleImage
    extra = 0
    fields = ("image", "is_cover", "created_at")
    readonly_fields = ("created_at",)
    verbose_name = "📸 Imagem do Prêmio"
    verbose_name_plural = "📸 Imagens do Prêmio"
    formset = RaffleImageInlineFormSet  # 🔥 LINHA CRÍTICA


# --- ABA INLINE: Vendedores (START) ---
class RaffleSellerInline(admin.TabularInline):
    model = RaffleSeller
    extra = 1
    autocomplete_fields = ("user",)

    fields = (
        "user",
        "commission_percent",
        "commission_fixed",
        "link_url",
    )

    verbose_name = "👨🏻‍💻Vendedor"
    verbose_name_plural = "👨🏻‍💻 Vendedores"

    def get_fields(self, request, obj=None):
        base_fields = ("user", "commission_percent", "commission_fixed")
        if obj is None or obj.pk is None:
            return base_fields
        return base_fields + ("link_url",)

    def get_readonly_fields(self, request, obj=None):
        if obj is None or obj.pk is None:
            return ()
        return ("link_url",)

    def link_url(self, obj: RaffleSeller):
        if not obj.pk or not obj.link_code:
            return "—"
        base_url = "http://localhost:8000"
        url = f"{base_url}/r/{obj.raffle.slug}?sellers_reference={obj.link_code}"
        return format_html("<a href='{0}' target='_blank'>{0}</a>", url)

    link_url.short_description = "Link do vendedor"


# --- ABA PRINCIPAL:  (START) ---
@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    form = RaffleAdminForm

    list_display = (
        "cover_image_thumb",
        "id_code",
        "title",
        "ticket_price_display",
        "prize_cost_display",
        "expected_revenue_display",
        "expected_profit_display",
        "max_tickets",
        "status",
        "created_at",
        "edit_link",
    )
    list_display_links = ("title",)
    list_filter = ("status", "created_at")
    search_fields = ("title", "slug")

    readonly_fields = (
        "id_code",
        "created_at",
        "updated_at",
        "slug",
        "expected_revenue",
        "expected_profit",
    )

    inlines = [RaffleImageInline, RaffleSellerInline]

    fieldsets = (
        (
            "📌 Informações Gerais",
            {
                "fields": (
                    "id_code",
                    "title",
                    "description",
                ),
                "description": "Campos principais da rifa.",
            },
        ),
        (
            "📋 Regras da Rifa",
            {
                "fields": (
                    "ends_at",
                    "ticket_price",
                    "digits_per_ticket",
                    "max_tickets",
                    "max_tickets_per_user",
                    "prize_cost",
                    "expected_revenue",
                    "expected_profit",
                    "status",
                ),
                "description": "Data de encerramento, status, preço do bilhete e limites de compra.",
            },
        ),
        (
            "🏆 Resultado da Rifa",
            {
                "fields": (
                    "winner_number",
                    "winner_user",
                ),
                "description": "Bilhete vencedor e usuário (se sorteado).",
            },
        ),
        (
            "🗂 Metadados",
            {
                "fields": (
                    "slug",
                    "created_at",
                    "updated_at",
                ),
                "description": "Informações de auditoria.",
            },
        ),
    )

    def _format_brl(self, value):
        if value is None:
            return "—"
        s = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {s}"

    # --- Métodos auxiliares do admin ---
    def cover_image_thumb(self, obj: Raffle):
        cover = obj.images.filter(is_cover=True).first() or obj.images.first()
        if cover and cover.image:
            return format_html(
                "<img src='{}' style='width: 60px; height: 60px; object-fit: cover; border-radius: 4px;' />",
                cover.image.url,
            )
        return "—"

    cover_image_thumb.short_description = "Imagem"

    def ticket_price_display(self, obj: Raffle):
        valor = obj.ticket_price / 100
        s = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {s}"

    ticket_price_display.short_description = "Preço do bilhete"

    def prize_cost_display(self, obj: Raffle):
        return self._format_brl(obj.prize_cost)

    prize_cost_display.short_description = "Custo (R$)"


    def expected_revenue_display(self, obj: Raffle):
        return self._format_brl(obj.expected_revenue)

    expected_revenue_display.short_description = "Faturamento (R$)"


    def expected_profit_display(self, obj: Raffle):
        return self._format_brl(obj.expected_profit)

    expected_profit_display.short_description = "Lucro (R$)"

    def edit_link(self, obj: Raffle):
        url = reverse(
            f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change",
            args=(obj.pk,),
        )
        return format_html("<a href='{}'>Editar</a>", url)

    edit_link.short_description = "Ações"
