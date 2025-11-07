from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.db import transaction

from .models import Lottery, Raffle, RaffleNumber


# Personalização global do Admin em português
admin.site.site_header = "Administração – Porto Seguro da Sorte"
admin.site.site_title = "Porto Seguro da Sorte – Admin"
admin.site.index_title = "Painel de Administração"


# ======== LOTTERY ========
@admin.register(Lottery)
class LotteryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "start_date",
        "end_date",
        "created_by",
        "created_at",
    )
    list_display_links = ("id", "name")
    search_fields = ("name", "description")
    list_filter = ("start_date", "end_date")
    date_hierarchy = "start_date"
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        ("Dados da campanha", {
            "fields": ("name", "description"),
        }),
        ("Período", {
            "fields": ("start_date", "end_date"),
        }),
        ("Controle", {
            "fields": ("created_by", "created_at", "updated_at"),
        }),
    )


# ======== RAFFLE ========
@admin.register(Raffle)
class RaffleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "categoria_pt",
        "campanha_pt",
        "preco_bilhete_pt",
        "status_pt",
        "inicio",
        "fim",
        "created_by",
        "created_at",
    )
    list_display_links = ("id", "title")
    search_fields = ("title", "description")
    list_filter = ("category", "status", "lottery")
    date_hierarchy = "start_date"
    ordering = ("-created_at",)

    # Campos de leitura para evitar edições indevidas
    readonly_fields = (
        "number_min",
        "number_max",
        "created_at",
        "updated_at",
        "preview_imagem_1",
    )

    # Para selects grandes
    raw_id_fields = ("created_by", "winner_user", "lottery")

    # Organização dos campos com títulos em português
    fieldsets = (
        ("Informações do produto", {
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
        ("Regras da rifa", {
            "fields": (
                "digits",
                "number_min",
                "number_max",
                "ticket_price_cents",
                "max_tickets_per_user",
            )
        }),
        ("Datas e status", {
            "fields": (
                "start_date",
                "end_date",
                "status",
            )
        }),
        ("Relacionamentos e controle", {
            "fields": (
                "lottery",
                "created_by",
                "created_at",
                "updated_at",
            )
        }),
        ("Resultado do sorteio", {
            "fields": (
                "winner_number",
                "winner_user",
            )
        }),
    )

    # Ações administrativas em português
    actions = ["gerar_bilhetes_por_digitos"]

    @admin.display(description="Categoria")
    def categoria_pt(self, obj: Raffle):
        return obj.get_category_display()

    @admin.display(description="Campanha")
    def campanha_pt(self, obj: Raffle):
        return obj.lottery.name if obj.lottery else "-"

    @admin.display(description="Preço do bilhete")
    def preco_bilhete_pt(self, obj: Raffle):
        # Formata centavos para R$ com 2 casas
        return f"R$ {obj.ticket_price_cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    @admin.display(description="Status")
    def status_pt(self, obj: Raffle):
        return obj.get_status_display()

    @admin.display(description="Início")
    def inicio(self, obj: Raffle):
        return obj.start_date

    @admin.display(description="Fim")
    def fim(self, obj: Raffle):
        return obj.end_date

    @admin.display(description="Pré-visualização")
    def preview_imagem_1(self, obj: Raffle):
        if obj.image_1:
            return format_html('<img src="{}" style="max-height:120px;border-radius:6px;" />', obj.image_1.url)
        return "-"

    @admin.action(description="Gerar todos os bilhetes (com base em 'digits')")
    def gerar_bilhetes_por_digitos(self, request, queryset):
        total_geral = 0
        with transaction.atomic():
            for raffle in queryset:
                gerados = raffle.generate_numbers_by_digits()
                total_geral += gerados
        self.message_user(
            request,
            f"Bilhetes gerados com sucesso. Total processado (somando rifas selecionadas): {total_geral}.",
            level=messages.SUCCESS,
        )


# ======== RAFFLE NUMBER ========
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

    @admin.display(description="Número")
    def numero_formatado(self, obj: RaffleNumber):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
