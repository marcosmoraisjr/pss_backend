# app/urls.py
# Arquivo de configuração de URLs (rotas) principal do projeto.

from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import RedirectView
from django.conf.urls.static import static
from django.conf import settings

# --- DRF / DRF-YASG (Swagger) ---
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import AllowAny

# JWT
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

# Views locais
from .views_contact import contato_suporte_admin
from .views import admin_dashboard_view, dashboard_metrics

# Importa os módulos de URL para que o schema os enxergue
import app_core.urls
import app_users.urls
import app_raffles.urls


# ============================
#  CONFIGURAÇÃO API_PATTERNS
# ============================
# Lista explícita de padrões de URL que o Swagger deve documentar.
# Apenas documenta — não afeta o funcionamento real.
API_PATTERNS = [
    path("api/v1/", include(app_core.urls)),
    path("api/v1/", include(app_users.urls)),
    path("api/v1/", include(app_raffles.urls)),

    # --- ROTAS DE AUTENTICAÇÃO HTML/SESSION ---
    path("api/v1/auth/", include("django.contrib.auth.urls")),
    path("api/v1/auth/", include("rest_framework.urls")),

    # --- ROTAS JWT com TAG "Autenticação" ---
    path(
        "api/v1/auth/token/",
        swagger_auto_schema(methods=["post"], tags=["Autenticação"])(TokenObtainPairView.as_view()),
        name="token_obtain_pair",
    ),
    path(
        "api/v1/auth/token/refresh/",
        swagger_auto_schema(methods=["post"], tags=["Autenticação"])(TokenRefreshView.as_view()),
        name="token_refresh",
    ),
]


# ============================
#  CONFIGURAÇÃO DO SCHEMA
# ============================
schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API",
        default_version="v1",
        description="Endpoints para manipulação do modelo de Usuário nativo do Django e APIs customizadas do projeto.",
    ),
    public=True,
    permission_classes=[AllowAny],   # permite que o NEXT consuma o schema
    patterns=API_PATTERNS,
)


# ============================
#  URLS DO PROJETO
# ============================
urlpatterns = [

    # Raiz => admin login
    path(
        "",
        RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False),
        name="root_redirect"
    ),

    # Contato/Suporte no Admin
    path("admin/contato/", contato_suporte_admin, name="admin_contato"),

    # Dashboard personalizado
    path(
        'admin/dashboard/',
        include('app_dashboard.urls', namespace='app_dashboard')
    ),

    # Admin
    path("admin/", admin.site.urls),

    # i18n
    path('i18n/', include('django.conf.urls.i18n')),

    # =======================================================
    # ROTAS DE AUTENTICAÇÃO (compatibilidade)
    # =======================================================
    path("accounts/", include("django.contrib.auth.urls")),
    path("api-auth/", include("rest_framework.urls")),

    # =======================================================
    # ROTAS DA API (VERSÃO V1)
    # =======================================================

    # Redirect da raiz da API para o Swagger UI
    path(
        "api/v1/",
        RedirectView.as_view(pattern_name="schema-swagger-ui", permanent=False),
        name="api-root-redirect",
    ),

    # Rotas reais da API
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),

    # =======================================================
    # DOCUMENTAÇÃO (SWAGGER / drf-yasg)
    # =======================================================

    # JSON/YAML
    re_path(
        r"^api/v1/swagger(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),

    # UI Swagger
    path(
        "api/v1/swagger/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
]


# Arquivos estáticos e mídia (DEBUG)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
