# app_audit/admin.py
from django.contrib import admin
from django.apps import apps
from django.utils.translation import gettext_lazy as _


def get_all_historical_models():
    """
    Retorna todos os models históricos gerados
    pelo django-simple-history.
    """
    historical_models = []

    for model in apps.get_models():
        if model.__name__.startswith("Historical"):
            historical_models.append(model)

    return historical_models


def humanize_historical_model(model):
    """
    Ajusta nomes amigáveis (pt-BR) para modelos históricos
    no Django Admin.
    """
    mapping = {
        # App Users
        "HistoricalUserProfile": (
            "Histórico de Perfil de Usuário",
            "Histórico de Perfis de Usuário",
        ),
        "HistoricalCustomUser": (
            "Histórico de Usuário",
            "Histórico de Usuários",
        ),

        # App Company (exemplo – ajuste se existir)
        "HistoricalCompany": (
            "Histórico de Empresa",
            "Histórico de Empresas",
        ),

        # App Orders (exemplo – ajuste se existir)
        "HistoricalOrder": (
            "Histórico de Pedido",
            "Histórico de Pedidos",
        ),

        # App Raffles / Tickets (exemplos)
        "HistoricalRaffle": (
            "Histórico de Rifa",
            "Histórico de Rifas",
        ),
        "HistoricalTicket": (
            "Histórico de Bilhete",
            "Histórico de Bilhetes",
        ),
    }

    if model.__name__ in mapping:
        singular, plural = mapping[model.__name__]
        model._meta.verbose_name = singular
        model._meta.verbose_name_plural = plural


class AuditBaseAdmin(admin.ModelAdmin):
    """
    Admin genérico para visualização de auditoria.
    Funciona para qualquer model histórico.
    """

    list_display = (
        "history_date_display",
        "history_user_display",
        "history_type_label",
        "__str__",
    )

    list_filter = (
        "history_type",
        "history_user",
        "history_date",
    )

    search_fields = ("history_user__username",)
    date_hierarchy = "history_date"
    ordering = ("-history_date",)

    # --- Métodos para Tradução dos Cabeçalhos ---
    @admin.display(description=_("Data da Alteração"), ordering="history_date")
    def history_date_display(self, obj):
        return obj.history_date

    @admin.display(description=_("Usuário"), ordering="history_user")
    def history_user_display(self, obj):
        return obj.history_user

    # 🔒 Tudo somente leitura
    def get_readonly_fields(self, request, obj=None):
        if self.model is None:
            return []
        return [field.name for field in self.model._meta.fields]

    # ❌ Bloqueia qualquer alteração manual
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    # UX: traduz o tipo de ação
    @admin.display(description=_("Ação"))
    def history_type_label(self, obj):
        return {
            "+": _("Criação"),
            "~": _("Alteração"),
            "-": _("Exclusão"),
        }.get(obj.history_type, obj.history_type)

    # 🔐 Segurança
    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser


# Registro dinâmico de todos os históricos
for model in get_all_historical_models():
    try:
        humanize_historical_model(model)
        admin.site.register(model, AuditBaseAdmin)
    except admin.sites.AlreadyRegistered:
        pass