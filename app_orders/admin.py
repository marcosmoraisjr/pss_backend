from decimal import Decimal

from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import Order


def format_brl_cents(value_cents: int | None) -> str:

    if value_cents is None:
        return "-"

    value = Decimal(value_cents) / Decimal("100")
    value_str = f"{value:,.2f}"
    value_str = value_str.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {value_str}"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_code",
        "user_name",
        "raffle_title",
        "total_amount_display",
        "status",
        "payment_method",
        "payment_gateway",
        "created_at",
        "paid_at",
        "admin_change_link",
    )
    list_display_links = ("order_code", "user_name")
    list_filter = (
        "status",
        "payment_method",
        "payment_gateway",
        "created_at",
        "paid_at",
    )
    search_fields = (
        "order_code",
        "user__email",
        "user__first_name",
        "user__last_name",
        "raffle__title",
    )
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    autocomplete_fields = ("user", "raffle")

    readonly_fields = (
        "id",
        "order_code",
        "created_at",
    )

    fieldsets = (
        (
            "Informações básicas",
            {
                "fields": (
                    "id",
                    "order_code",
                    "user",
                    "raffle",
                    "status",
                    "payment_method",
                    "payment_gateway",
                    "created_at",
                    "paid_at",
                    "expires_at",
                )
            },
        ),
        (
            "Valores",
            {
                "fields": (
                    "total_amount",
                    "gateway_fee",
                    "amount_paid",
                    "gateway_commission",
                    "seller_commission_percent",
                    "seller_commission_amount",
                )
            },
        ),
        (
            "Cartão de crédito",
            {
                "classes": ("collapse",),
                "fields": (
                    "card_brand",
                    "card_last4",
                    "card_holder_name",
                    "installments",
                ),
            },
        ),
        (
            "Pix",
            {
                "classes": ("collapse",),
                "fields": (
                    "pix_qr_code_payload",
                    "pix_qr_code_image_url",
                    "pix_expires_at",
                ),
            },
        ),
        (
            "Gateway",
            {
                "classes": ("collapse",),
                "fields": (
                    "gateway_transaction_id",
                    "gateway_payload",
                ),
            },
        ),
    )


    def user_name(self, obj: Order) -> str:
        full_name = getattr(obj.user, "get_full_name", None)
        if callable(full_name):
            name = full_name()
            if name:
                return name
        return getattr(obj.user, "email", str(obj.user))

    user_name.short_description = "Usuário"
    user_name.admin_order_field = "user__email"

    def raffle_title(self, obj: Order) -> str:
        return getattr(obj.raffle, "title", str(obj.raffle))

    raffle_title.short_description = "Rifa"
    raffle_title.admin_order_field = "raffle__title"

    def total_amount_display(self, obj: Order) -> str:
        return format_brl_cents(obj.total_amount)

    total_amount_display.short_description = "Valor total"
    total_amount_display.admin_order_field = "total_amount"

    def admin_change_link(self, obj: Order) -> str:
        url = reverse("admin:app_orders_order_change", args=[obj.pk])
        return format_html('<a href="{}" class="button">Editar</a>', url)

    admin_change_link.short_description = "Ações"
