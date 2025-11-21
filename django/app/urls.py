# app/urls.py
# Arquivo de configuracao de URLs (rotas) principal do projeto.
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf.urls.static import static
from django.conf import settings

# --- IMPORTS DE TERCEIROS (DRF-YASG para Documentacao) ---
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated

# --- IMPORTS DE VIEWS LOCAIS ---
from .views_contact import contato_suporte_admin
from .views import scalar_docs_view

# --- IMPORTACOES DE MODULOS DE URL PARA SWAGGER ---
import app_core.urls
import app_users.urls
import app_raffles.urls
import app_auth.urls


# --- CONFIGURACAO DRF-YASG (OPENAPI) ---
API_PATTERNS = [
    path("api/v1/", include(app_core.urls)),
    path("api/v1/", include(app_users.urls)),
    path("api/v1/", include(app_auth.urls)),
    path("api/v1/", include(app_raffles.urls)),
]

schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API",
        default_version="v1",
        description="Endpoints para manipulacao do modelo de Usuario nativo do Django e APIs customizadas do projeto.",
    ),
    public=True,
    permission_classes=[IsAuthenticated],
    patterns=API_PATTERNS,
)

# --- DEFINICAO DE URL PATTERNS ---
urlpatterns = [
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False), name="root_redirect"),
    path("admin/contato/", contato_suporte_admin, name="admin_contato"),
    path("admin/dashboard/", include("app_dashboard.urls", namespace="app_dashboard")),
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),

    # 2. rotas de autenticacao
    path("accounts/", include("django.contrib.auth.urls")),
    path("api-auth/", include("rest_framework.urls")),

    # 3. rotas da API (versao v1)
    path("api/v1/", RedirectView.as_view(pattern_name="api-docs", permanent=False), name="api-root-redirect"),
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),
    path("api/v1/", include("app_auth.urls")),

    path("api/v1/schema/", schema_view.without_ui(cache_timeout=0), name="schema-json"),
    path("api/docs", scalar_docs_view, name="api-docs"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
