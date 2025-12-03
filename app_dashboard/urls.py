# app_dashboard/urls.py (COMPLETO E CORRIGIDO)
from django.urls import path
# As views dependem dos models. A importação delas aqui é segura,
# pois o módulo urls.py só é importado após o App Registry estar pronto (pelo app/urls.py).
from .views import dashboard2_view, dashboard1_view 

app_name = "app_dashboard"

urlpatterns = [
    # 4. Rota Simples (URL: /admin/dashboard/dash/)
    path("dash1/", dashboard1_view, name="dash1"),

    # 5. Rota Simples (URL: /admin/dashboard/dash/)
    path("dash2/", dashboard2_view, name="dash2"),
]