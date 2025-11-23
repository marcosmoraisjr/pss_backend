# app/urls.py (Versão Refatorada)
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

# REMOVER AS VIEWS ORIGINAIS DO JWT, pois estamos usando as customizadas
# from rest_framework_simplejwt.views import (
#     TokenObtainPairView,
#     TokenRefreshView,
#     TokenVerifyView,
#     TokenBlacklistView,
# )

# Views locais
from .views_contact import contato_suporte_admin
from .views import admin_dashboard_view, dashboard_metrics

# Importa os módulos de URL para que o schema os enxergue
import app_core.urls
import app_users.urls
import app_raffles.urls
import app_auth.nãoestausando_urls  # <--- NOVO IMPORT


# ============================
#   CONFIGURAÇÃO API_PATTERNS
# ============================
API_PATTERNS = [
    path("api/v1/", include(app_core.urls)),
    path("api/v1/", include(app_users.urls)),
    path("api/v1/", include(app_raffles.urls)),

    # --- ROTAS DE AUTENTICAÇÃO HTML/SESSION ---
    path("api/v1/auth/", include("django.contrib.auth.urls")),
    path("api/v1/auth/", include("rest_framework.urls")),

    # --- ROTAS JWT MOVIDAS PARA app_auth ---
    path("api/v1/auth/", include(app_auth.nãoestausando_urls)), # <--- NOVO INCLUDE CONCISO

    # AS ROTAS JWT ANTERIORES FORAM REMOVIDAS DAQUI
]


# ============================
#   CONFIGURAÇÃO DO SCHEMA
# ============================
schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API",
        default_version="v1",
        description="Endpoints para manipulação do modelo de Usuário nativo do Django e APIs customizadas do projeto.",
    ),
    public=True,
    permission_classes=[AllowAny],
    patterns=API_PATTERNS,
)


# ============================
#   URLS DO PROJETO
# ============================
urlpatterns = [

    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False), name="root_redirect"),

    path("admin/contato/", contato_suporte_admin, name="admin_contato"),

    path('admin/dashboard/', include('app_dashboard.urls', namespace='app_dashboard')),

    path("admin/", admin.site.urls),

    path('i18n/', include('django.conf.urls.i18n')),

    # Autenticação Django/DRF
    path("accounts/", include("django.contrib.auth.urls")),
    path("api-auth/", include("rest_framework.urls")),

    # Redirect raiz API → Swagger
    path(
        "api/v1/",
        RedirectView.as_view(pattern_name="schema-swagger-ui", permanent=False),
        name="api-root-redirect",
    ),

    # Rotas reais da API
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),

    # Documentação
    re_path(
        r"^api/v1/swagger(?P<format>\.json|\.yaml)$",
        swagger_auto_schema(
            method='get', # <--- CORRIGIDO: Especifica o método GET
            tags=["Documentação"], 
            operation_summary="Obter schema OpenAPI/Swagger no formato JSON/YAML"
        )(
            schema_view.without_ui(cache_timeout=0)
        ),
        name="schema-json",
    ),
    path(
        "api/v1/swagger/",
        swagger_auto_schema(
            method='get', # <--- CORRIGIDO: Especifica o método GET
            tags=["Documentação"], 
            operation_summary="Interface interativa Swagger UI para a API"
        )(
            schema_view.with_ui("swagger", cache_timeout=0)
        ),
        name="schema-swagger-ui",
    ),
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)