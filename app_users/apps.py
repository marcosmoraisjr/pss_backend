# app_users/apps.py (CORRIGIDO)
from django.apps import AppConfig


class AppUsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app_users"

    def ready(self):
        # O código dentro do 'ready' deve estar corretamente indentado.
        import app_users.signals  # noqa