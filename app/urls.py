# app/urls.py (PRINCIPAL - COMPLETO E CORRIGIDO)
"""
URLConf principal do projeto.
Inclui:
 - rotas do admin (Django)
 - i18n (set_language)
 - includes para apps: app_core, app_users, app_raffles, app_auth
 - Swagger (drf_yasg) com patterns da API
"""

from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import RedirectView
from django.conf.urls.static import static
from django.conf import settings

# Swagger / drf_yasg
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import AllowAny
from drf_yasg.utils import swagger_auto_schema
from django.views.generic import TemplateView

# Views do dashboard (Importar todas as views do app_dashboard usadas fora do include)
from app_dashboard.views import admin_dashboard_view, admin_dashboard_metrics, meu_dashboard_view, dashboard_completo_view

# views de suporte do admin (contato)
from app_users.views_contact import contato_suporte_admin

# Inclui urls dos apps
# Exposição das URLs internas como patterns para o Swagger usar (API_PATTERNS)
API_PATTERNS = [
    
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),
    path("api/v1/", include("app_orders.urls")),
    path("api/v1/", include("app_auth.urls")),
]

# ---------------------------------------------------------------
# 🎯 Definição de Tags para o Swagger
# ---------------------------------------------------------------
TAGS = [
    {'name': '🔐 Autenticação', 'description': 'Login, Logout, Tokens.'},
    {'name': '👤 Usuários', 'description': 'CRUD de usuários e perfis (inclui /me, /avatar).'},
    {'name': '👥 Grupos', 'description': 'Gerenciamento de grupos de permissão.'},
    {'name': '🎟️ Rifas', 'description': 'Criação e gerenciamento de rifas e sorteios.'},
    {'name': '🎫 Bilhetes', 'description': 'Gerenciamento de bilhetes de rifas.'},
    {'name': '📑 Documentação', 'description': 'Endpoints do Swagger.'},
]
# ---------------------------------------------------------------

schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API",
        default_version="v1",
        description="Endpoints para o projeto (Usuários, Rifas, Autenticação).",
        tags=TAGS, 
    ),
    public=True,
    permission_classes=[AllowAny],
    patterns=API_PATTERNS,
)

urlpatterns = [
    # Root → admin login (redirect)
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False), name="root"),

    # Página de contato do admin
    path("admin/contato/", contato_suporte_admin, name="admin_contato"),

    # Dashboard do admin (INCLUSÃO ÚNICA E CORRETA)
    # Rota base: /admin/dashboard/ que usa as URLs definidas em app_dashboard.urls
    path("admin/dashboard/", include("app_dashboard.urls", namespace="app_dashboard")),

    # Admin padrão
    path("admin/", admin.site.urls),

    # i18n (set_language)
    path("i18n/", include("django.conf.urls.i18n")),

    # Accounts padrão (web session/password reset)
    path("accounts/", include("django.contrib.auth.urls")),

    # API root redireciona para Swagger UI
    path(
        "api/v1/",
        RedirectView.as_view(pattern_name="schema-swagger-ui", permanent=False),
        name="api-root-redirect",
    ),

    # Documentação / Swagger
    re_path(
        r"^api/v1/swagger(?P<format>\.json|\.yaml)$",
        swagger_auto_schema(method="get", tags=["📑 Documentação"], operation_summary="Obter schema JSON/YAML")(
            schema_view.without_ui(cache_timeout=0)
        ),
        name="schema-json",
    ),
    path(
        "api/v1/swagger/",
        swagger_auto_schema(method="get", tags=["📑 Documentação"], operation_summary="Swagger UI")(
            schema_view.with_ui("swagger", cache_timeout=0)
        ),
        name="schema-swagger-ui",
    ),

    # Inclui as urls reais da API (repetimos aqui para garantir funcionamento em runtime)
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),
    path("api/v1/", include("app_orders.urls")),

    path("api/v1/", include("app_auth.urls")),

    path("app-core/", include("app_core.urls")),

    # REMOVIDAS INCLUSÕES DUPLICADAS
    # path('meus-dashboards/', include('app_dashboard.urls', namespace='app_dashboard')), 
    # path('meu-dashboard/', include('app_dashboard.urls')),
    
    #duas formas para testar csrf
    path("app-tests-csrf/", include("app_tests_csrf.urls")),  
    # V1: redireciona para o arquivo estático
    path(
        "v1/teste_csrf/",
        RedirectView.as_view(
            url="/static/app_tests_csrf/test_csrf.html",
            permanent=False,
        ),
        name="csrf_test_v1",
    ),

    # V2: renderiza o template Django
    path(
        "v2/teste_csrf/",
        TemplateView.as_view(
            template_name="app_tests_csrf/test_csrf.html",
        ),
        name="csrf_test_v2",
    ),
    
]

# Em DEBUG sirva media (útil para avatars em dev)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)