# app_dashboard/apps.py
from django.apps import AppConfig


class AppDashboardConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app_dashboard"
    verbose_name = "Dashboard (PSS)"

    def ready(self):
        """
        Lugar seguro para executar importações que dependem do app registry.
        NÃO importe modelos no nível do módulo deste arquivo. Se precisar
        registrar signals ou executar inicialização que dependa de modelos,
        importe-os aqui (dentro deste método).
        """

        # Exemplo de import seguro (descomente se realmente precisar):
        # from django.contrib.admin.models import LogEntry   # OK aqui, se precisar apenas importar
        # from . import signals  # importar signals que registram handlers

        # Se você quiser executar alguma ação que use modelos, faça aqui.
        # Evite consultas pesadas — isso é chamado toda vez que o Django inicia.
        return
