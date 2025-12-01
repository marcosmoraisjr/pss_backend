# app_dashboard/apps.py (COMPLETO E CORRIGIDO)
from django.apps import AppConfig


class AppDashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app_dashboard"
    verbose_name = "Métricas"
    
    def ready(self):
        """
        Lugar seguro para executar inicializações que dependem do App Registry.
        Não insira importações de views ou models aqui, a menos que sejam usadas
        apenas dentro deste método e não no nível do módulo.
        """
        return