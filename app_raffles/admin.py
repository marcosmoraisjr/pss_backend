# app_raffles/admin.py
from decimal import Decimal
from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from app_raffles.models import Raffle, RaffleImage, RaffleSeller


# --- ABA INLINE: Imagens do Prêmio (START) ---
class RaffleImageInline(admin.TabularInline):
    model = RaffleImage
    extra = 0
    fields = ("image", "is_cover", "created_at")
    readonly_fields = ("created_at",)
    verbose_name = "📸 Imagem do Prêmio"
    verbose_name_plural = "📸 Imagens do Prêmio"

    # Se usar tema com suporte a abas para inlines, pode adicionar classes aqui:
    # classes = ("suit-tab-inline", "suit-tab-images")        # django-suit example
    # classes = ("jazzmin-tab", "tab-images")                 # jazzmin example
    # classes = ("grp-collapse grp-closed",)                  # grappelli example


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
    readonly_fields = ("link_url",)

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

    # classes para tema (opcional)
    # classes = ("suit-tab-inline", "suit-tab-sellers")        # django-suit example
    # classes = ("jazzmin-tab", "tab-sellers")                  # jazzmin example
# --- ABA INLINE: Vendedores (END) ---


# --- FORM: RaffleAdminForm (START) ---
class RaffleAdminForm(forms.ModelForm):
    ticket_price = forms.DecimalField(
        label="Preço do bilhete (R$)",
        max_digits=10,
        decimal_places=2,
        localize=True,
        widget=forms.TextInput(
            attrs={
                "class": "vTextField",
                "inputmode": "decimal",
            }
        ),
    )

    class Meta:
        model = Raffle
        fields = (
            "title",
            "description",
            "ticket_price",
            "max_tickets",
            "max_tickets_per_user",
            "status",
            "ends_at",
            "slug",
            "winner_number",
            "winner_user",
        )
        labels = {
            "title": "Título da rifa:",
            "description": "Prêmio:",
            "max_tickets": "Máximo de bilhetes:",
            "max_tickets_per_user": "Máximo de bilhetes por usuário:",
            "status": "Situação:",
        }
        help_texts = {
            "max_tickets": "Máximo de bilhetes da rifa",
            "max_tickets_per_user": "Máximo de bilhetes que cada usuário pode comprar",
        }

    class Media:
        js = ("admin/js/raffle_ticket_price_mask.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.ticket_price is not None:
            self.initial["ticket_price"] = (Decimal(self.instance.ticket_price) / Decimal("100"))

    def clean_ticket_price(self):
        value = self.cleaned_data.get("ticket_price")
        if value is None:
            return 0
        centavos = int((value * 100).quantize(Decimal("1")))
        return centavos
# --- FORM: RaffleAdminForm (END) ---

# --- ABA PRINCIPAL: RaffleAdmin (START) ---
@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    form = RaffleAdminForm

    list_display = (
        "cover_image_thumb",
        "title",
        "ticket_price_display",
        "max_tickets",
        "status",
        "created_at",
        "edit_link",
    )
    list_display_links = ("title",)
    list_filter = ("status", "created_at")
    search_fields = ("title", "slug")

    # campos somente leitura
    readonly_fields = ("created_at", "updated_at", "slug")

    # inlines — A ordem das abas Inline é definida por esta lista:
    # 3. 📸 Imagens do Prêmio
    # 4. 👨🏻‍💻 Vendedores
    inlines = [RaffleImageInline, RaffleSellerInline]

    # Fieldsets organizados em "abas" lógicas (visuais dependem do tema admin)
    # A ordem das abas/fieldsets é definida aqui:
    fieldsets = (
        (
            "📌 Informações Gerais",  # 1ª Posição
            {
                "fields": (
                    "title",
                    "description",
                ),
                "description": "Campos principais da rifa.",
            },
        ),
        (
            "📋 Regras da Rifa", # 2ª Posição
            {
                "fields": (
                    "ends_at",
                    "ticket_price",
                    "max_tickets",
                    "max_tickets_per_user",
                    "status",
                ),
                "description": "Data de encerramento, status, preço do bilhete e limites de compra. (Imagens e Vendedores são inlines que virão após esta aba.)",
            },
        ),
        # Os Inlines (Imagens e Vendedores) aparecerão automaticamente após o último fieldset/aba antes de Resultado/Metadados.
        (
            "🏆 Resultado da Rifa", # 5ª Posição (Movido para o final, antes de Metadados)
            {
                "fields": (
                    "winner_number",
                    "winner_user",
                ),
                "description": "Bilhete vencedor e usuário (se sorteado).",
            },
        ),
        (
            "🗂 Metadados", # 6ª Posição (Última)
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

# 📌 --- ABA PRINCIPAL: RaffleAdmin (END) ---

    def cover_image_thumb(self, obj: Raffle):
        cover = obj.images.filter(is_cover=True).first() or obj.images.first()
        if cover and cover.image:
            return format_html(
                "<img src='{}' style='width: 60px; height: 60px; "
                "object-fit: cover; border-radius: 4px;' />",
                cover.image.url,
            )
        return "—"

    cover_image_thumb.short_description = "Imagem"

    def ticket_price_display(self, obj: Raffle):
        valor = obj.ticket_price / 100
        s = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {s}"

    ticket_price_display.short_description = "Preço do bilhete"

    def edit_link(self, obj: Raffle):
        url = reverse(
            f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change",
            args=(obj.pk,),
        )
        return format_html("<a href='{}'>Editar</a>", url)

    edit_link.short_description = "Ações"