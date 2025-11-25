from decimal import Decimal
from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from app_raffles.models import Raffle, RaffleImage, RaffleSeller

class RaffleImageInline(admin.TabularInline):
    model = RaffleImage
    extra = 0
    fields = ("image", "is_cover", "created_at")
    readonly_fields = ("created_at",)

class RaffleSellerInline(admin.TabularInline):
    model = RaffleSeller
    extra = 1
    autocomplete_fields = ("user",)

    # por padrão (quando já existe rifa) vamos mostrar o link
    fields = (
        "user",
        "commission_percent",
        "commission_fixed",
        "link_url",
    )
    readonly_fields = ("link_url",)

    verbose_name = "Vendedor"
    verbose_name_plural = "Vendedores"

    def get_fields(self, request, obj=None):
        """
        obj = Raffle (pai da inline)
        Quando a rifa ainda NÃO existe (tela de adicionar rifa),
        não mostramos a coluna do link.
        """
        base_fields = ("user", "commission_percent", "commission_fixed")
        if obj is None or obj.pk is None:
            # criando rifa nova: sem link
            return base_fields
        # rifa já salva: mostramos também a URL
        return base_fields + ("link_url",)

    def get_readonly_fields(self, request, obj=None):
        if obj is None or obj.pk is None:
            # sem link na criação
            return ()
        return ("link_url",)

    def link_url(self, obj: RaffleSeller):
        """
        Campo somente leitura, mostrando a URL completa do link do vendedor.
        """
        if not obj.pk or not obj.link_code:
            return "—"

        # você pode hardcodar ou pegar do settings
        # base_url = getattr(settings, "SITE_URL", "http://localhost:8000")
        base_url = "http://localhost:8000"

        # param com correção de typo: sellers_reference
        url = f"{base_url}/r/{obj.raffle.slug}?sellers_reference={obj.link_code}"

        return format_html("<a href='{0}' target='_blank'>{0}</a>", url)

    link_url.short_description = "Link do vendedor"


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
        )
        labels = {
            "title": "Título da rifa",
            "description": "Descrição",
            "max_tickets": "Máximo de bilhetes",
            "max_tickets_per_user": "Máximo de bilhetes por usuário",
            "status": "Status",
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
            self.initial["ticket_price"] = (
                Decimal(self.instance.ticket_price) / Decimal("100")
            )

    def clean_ticket_price(self):
        value = self.cleaned_data.get("ticket_price")
        if value is None:
            return 0

        centavos = int((value * 100).quantize(Decimal("1")))
        return centavos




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

    readonly_fields = ("created_at", "updated_at", "slug")

    fields = (
        "title",
        "description",
        "ticket_price",
        "max_tickets",
        "max_tickets_per_user",
        "status",
    )

    inlines = [RaffleImageInline, RaffleSellerInline]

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
