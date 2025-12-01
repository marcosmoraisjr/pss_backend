# app_dashboard/urls.py (COMPLETO E CORRIGIDO)
from django.urls import path
# As views dependem dos models. A importação delas aqui é segura,
# pois o módulo urls.py só é importado após o App Registry estar pronto (pelo app/urls.py).
from .views import dashboard2_view, dashboard1_view, dashboard_completo_view, admin_dashboard_view, admin_dashboard_metrics

app_name = "app_dashboard"

urlpatterns = [
    # 1. Rota Base: Mapeia para /admin/dashboard/ (usa o templates/admin/dashboard1.html)
    path("", admin_dashboard_view, name="admin_dashboard"),
    
    # 2. Rota de Métricas (Endpoint AJAX)
    path("metrics/", admin_dashboard_metrics, name="admin_dashboard_metrics"),
    
    # 3. Rota Completa (URL: /admin/dashboard/completo/)
    path("completo/", dashboard_completo_view, name="dashboard_completo"),
    
    # 4. Rota Simples (URL: /admin/dashboard/dash/)
    path("dash1/", dashboard1_view, name="dash1"),

    # 5. Rota Simples (URL: /admin/dashboard/dash/)
    path("dash2/", dashboard2_view, name="dash2"),
]