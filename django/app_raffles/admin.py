import re
from decimal import Decimal

from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from app_tickets.services import annotate_raffles_with_available_tickets

from .models import Raffle, RaffleImage, RaffleStatus


class RaffleAdminForm(forms.ModelForm):
    ticket_price = forms.CharField(
        label="Preco do bilhete (R$)",
        help_text="Informe o valor em reais; salvaremos em centavos para precisao.",
        widget=forms.TextInput(
            attrs={
                "class": "vTextField raffle-price-input",
                "inputmode": "decimal",
                "placeholder": "R$ 15,50",
                "autocomplete": "off",
            }
        ),
    )
    draw_at = forms.DateTimeField(
        label="Data/hora do sorteio",
        widget=forms.DateTimeInput(
            attrs={
                "type": "datetime-local",
                "class": "vDateTimeInput",
            },
            format="%Y-%m-%dT%H:%M",
        ),
        input_formats=["%Y-%m-%dT%H:%M"],
    )

    class Meta:
        model = Raffle
        exclude = ("slug",)

    class Media:
        js = ("app_raffles/js/admin_price_input.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.ticket_price:
            value_brl = Decimal(self.instance.ticket_price) / Decimal("100")
            self.initial["ticket_price"] = f"{value_brl:.2f}".replace(".", ",")
        if not self.initial.get("draw_at"):
            now_local = timezone.localtime(timezone.now())
            self.initial["draw_at"] = now_local.strftime("%Y-%m-%dT%H:%M")

    def clean_ticket_price(self):
        raw = str(self.cleaned_data.get("ticket_price") or "").strip()
        if not raw:
            raise forms.ValidationError("Informe o preco do bilhete.")

        numeric = re.sub(r"[^\d,\.]", "", raw)
        if not numeric:
            raise forms.ValidationError("Informe um valor valido.")

        if "," in numeric and "." in numeric:
            numeric = numeric.replace(".", "").replace(",", ".")
        else:
            numeric = numeric.replace(",", ".")

        try:
            value = Decimal(numeric)
        except Exception:
            raise forms.ValidationError("Informe um valor valido.")

        if value <= 0:
            raise forms.ValidationError("O preco deve ser maior que zero.")

        cents = int((value.quantize(Decimal("0.01"))) * 100)
        return cents

    def clean_draw_at(self):
        dt = self.cleaned_data.get("draw_at")
        if not dt:
            raise forms.ValidationError("Informe a data e hora do sorteio.")
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt, timezone.get_current_timezone())
        return dt


class RaffleImageInline(admin.TabularInline):
    model = RaffleImage
    extra = 1
    fields = ("image_url", "sort_order", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("sort_order",)
    show_change_link = True


@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    form = RaffleAdminForm
    list_display = (
        "title",
        "ticket_price_display",
        "available_tickets_display",
        "status_badge", 
        "draw_at",
        "created_at",
        "view_edit_link",
    )
    list_display_links = ("title",)
    list_filter = (
        "status", 
        ("draw_at", admin.DateFieldListFilter),
        ("created_at", admin.DateFieldListFilter),
    )
    search_fields = ("title", "description")
    search_help_text = "Busque por titulo ou descricao."
    ordering = ("-created_at",)
    inlines = (RaffleImageInline,)
    list_per_page = 25
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "draw_at"
    save_on_top = True
    exclude = ("slug",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return annotate_raffles_with_available_tickets(qs)

    def get_fieldsets(self, request, obj=None):
        base_fields = (
            "title",
            "description",
            "ticket_price",
            "max_tickets",
            "max_tickets_per_user",
            "status",
            "draw_at",
        )

        fieldsets = [
            (
                "Informacoes da rifa",
                {"fields": base_fields},
            ),
        ]

        if obj:
            fieldsets.append(
                (
                    "Auditoria",
                    {"fields": ("created_at", "updated_at")},
                )
            )

        return fieldsets

    @admin.display(ordering="status", description="Status")
    def status_badge(self, obj: Raffle) -> str:
        color_map = {
            RaffleStatus.ACTIVE: "#047857",
            RaffleStatus.DRAFT: "#6B7280",
            RaffleStatus.FINISHED: "#1F2937",
            RaffleStatus.CANCELED: "#B91C1C",
        }
        label = obj.get_status_display()
        color = color_map.get(obj.status, "#6B7280")
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;'
            "border-radius:12px;font-weight:600;color:#fff;background:{};"
            '">'
            "{}</span>",
            color,
            label,
        )

    @admin.display(ordering="ticket_price", description="Preco (R$)")
    def ticket_price_display(self, obj: Raffle) -> str:
        price_brl = Decimal(obj.ticket_price) / Decimal("100")
        return f"R$ {price_brl:.2f}"

    @admin.display(ordering="available_tickets", description="Bilhetes disponiveis")
    def available_tickets_display(self, obj: Raffle) -> str:
        available = getattr(obj, "available_tickets", None)
        used = getattr(obj, "used_tickets", None)

        if available is None or used is None:
            return f"{obj.max_tickets} total"

        return f"{available} livres | {used} usados"

    @admin.display(description="Editar")
    def view_edit_link(self, obj: Raffle) -> str:
        url = reverse("admin:app_raffles_raffle_change", args=[obj.pk])

        edit_icon = """
            <svg xmlns="http://www.w3.org/2000/svg" 
                 width="18" height="18" viewBox="0 0 24 24" 
                 fill="none" stroke="white" stroke-width="2" 
                 stroke-linecap="round" stroke-linejoin="round">
                 <path d="M12 20h9" />
                 <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z" />
            </svg>
        """

        return format_html(
            '<a style="padding:6px 8px;border-radius:6px;'
            'background:#1f2937;display:inline-flex;align-items:center;'
            'justify-content:center;" href="{}">{}</a>',
            url,
            format_html(edit_icon),
        )