from django.contrib import admin, messages
from django.utils.html import format_html
from django.db import transaction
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

    list_display = (
        "id",
        "title",
        "categoria_pt",
        "preco_bilhete_pt",
        "status_pt",
        "inicio",
        "fim",
        "created_by",
        "created_at",
    )
    list_display_links = ("id", "title")
    search_fields = ("title", "description")
    list_filter = ("category", "status", "created_by")
    date_hierarchy = "start_date"
    ordering = ("-created_at",)

    readonly_fields = (
        "number_min",
        "number_max",
        "created_by",
        "created_at",
        "updated_at",
        "preview_imagem_1",
    )

    raw_id_fields = ("winner_user",)

    fieldsets = (
        ("Informações da Rifa", {
            "fields": (
                "title",
                "description",
                "category",
                "image_1",
                "image_2",
                "image_3",
                "image_4",
                "image_5",
                "preview_imagem_1",
            )
        }),
        ("Regras da Rifa", {
            "fields": (
                "digits",
                "number_min",
                "number_max",
                "ticket_price_cents",
                "max_tickets_per_user",
            )
        }),
        ("Datas e Status", {
            "fields": (
                "start_date",
                "end_date",
                "status",
            )
        }),
        ("Resultado", {
            "fields": (
                "winner_number",
                "winner_user",
            )
        }),
        ("Controle", {
            "fields": (
                "created_by",
                "created_at",
                "updated_at",
            )
        }),
    )

    actions = ["gerar_bilhetes_por_digitos"]

    # ====== Colunas personalizadas ======

    def categoria_pt(self, obj):
        return obj.get_category_display()
    categoria_pt.short_description = "Categoria"
    categoria_pt.admin_order_field = "category"

    def preco_bilhete_pt(self, obj):
        return f"R$ {obj.ticket_price_cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    preco_bilhete_pt.short_description = "Preço do bilhete"
    preco_bilhete_pt.admin_order_field = "ticket_price_cents"

    def status_pt(self, obj):
        return obj.get_status_display()
    status_pt.short_description = "Status"
    status_pt.admin_order_field = "status"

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

    def gerar_bilhetes_por_digitos(self, request, queryset):
        total_geral = 0
        with transaction.atomic():
            for raffle in queryset:
                total_geral += raffle.generate_numbers_by_digits()
        self.message_user(
            request,
            f"Bilhetes gerados com sucesso. Total processado: {total_geral}.",
            level=messages.SUCCESS,
        )
    gerar_bilhetes_por_digitos.short_description = "Gerar bilhetes (com base em dígitos)"


@admin.register(RaffleNumber)
class RaffleNumberAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "numero_formatado",
        "raffle",
        "reserved_until",
        "sold_to_user",
    )
    list_display_links = ("id", "numero_formatado")
    search_fields = ("raffle__title", "number_value")
    list_filter = ("reserved_until", "sold_to_user", "raffle")
    ordering = ("raffle", "number_value")
    raw_id_fields = ("raffle", "sold_to_user")
    list_select_related = ("raffle",)

    def numero_formatado(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
    numero_formatado.short_description = "Número"
    numero_formatado.admin_order_field = "number_value"
