# app_orders/apps.py
from django.apps import AppConfig

class AppOrdersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app_orders"
    verbose_name = "Gestão de Pedidos"
