# app_audit/admin.py
from django.contrib import admin
from django.apps import apps
from django.utils.translation import gettext_lazy as _


class AuditBaseAdmin(admin.ModelAdmin):
    """
    Admin genérico somente leitura para auditoria.
    """

    list_display = (
        "history_date",
        "history_user",
        "history_type_label",
        "__str__",
    )

    list_filter = ("history_type", "history_user", "history_date")
    search_fields = ("history_user__username",)
    date_hierarchy = "history_date"
    ordering = ("-history_date",)

    def get_readonly_fields(self, request, obj=None):
        return [f.name for f in self.model._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description=_("Ação"))
    def history_type_label(self, obj):
        return {
            "+": _("Criação"),
            "~": _("Alteração"),
            "-": _("Exclusão"),
        }.get(obj.history_type, obj.history_type)

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

def has_module_permission(self, request):
    """
    Permite acesso ao módulo de auditoria apenas para superusuários e/ou usuários do grupo "AUDITORIA 
    """
    user = request.user
    return user.is_superuser or user.groups.filter(name="AUDITORIA").exists()

def register_audit_proxy_if_exists(app_label, model_name, verbose_singular, verbose_plural):
    """
    Registra um Proxy Model de auditoria APENAS se o
    Historical<Model> realmente existir.
    """
    try:
        HistoricalModel = apps.get_model(app_label, f"Historical{model_name}")
    except LookupError:
        # Histórico não existe → ignora silenciosamente
        return

    class Meta:
        proxy = True
        app_label = "app_audit"
        verbose_name = verbose_singular
        verbose_name_plural = verbose_plural

    AuditProxy = type(
        f"AuditHistorical{model_name}",
        (HistoricalModel,),
        {
            "__module__": __name__,
            "Meta": Meta,
        },
    )

    try:
        admin.site.register(AuditProxy, AuditBaseAdmin)
    except admin.sites.AlreadyRegistered:
        pass


# =========================
# REGISTROS DE AUDITORIA
# =========================

# app_users
register_audit_proxy_if_exists(
    "app_users",
    "UserProfile",
    "Histórico de Perfil de Usuário",
    "Histórico de Perfis de Usuário",
)

# app_orders
register_audit_proxy_if_exists(
    "app_orders",
    "Order",
    "Histórico de Pedido",
    "Histórico de Pedidos",
)

# app_raffles
register_audit_proxy_if_exists(
    "app_raffles",
    "Raffle",
    "Histórico de Rifa",
    "Histórico de Rifas",
)

# app_pagarme (AJUSTE O NOME DO MODEL SE NECESSÁRIO)
register_audit_proxy_if_exists(
    "app_pagarme",
    "Transaction",  # ou Payment, Charge, etc.
    "Histórico de Pagamento",
    "Histórico de Pagamentos",
)
