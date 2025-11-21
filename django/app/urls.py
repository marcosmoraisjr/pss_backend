# app/urls.py
# Arquivo de configuração de URLs (rotas) principal do projeto.
from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import RedirectView
from django.conf.urls.static import static
from django.conf import settings

# --- IMPORTS DE TERCEIROS (DRF-YASG para Documentação) ---
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated

# --- IMPORTS DE VIEWS LOCAIS ---
# Views locais (mantidas)
from .views_contact import contato_suporte_admin
from .views import admin_dashboard_view, dashboard_metrics 

# --- IMPORTAÇÕES DE MÓDULOS DE URL PARA SWAGGER ---
# Importa os módulos de URL diretamente para que o Swagger possa inspecioná-los.
import app_core.urls
import app_users.urls
import app_raffles.urls


# --- CONFIGURAÇÃO DRF-YASG (SWAGGER/OPENAPI) ---
# Lista explícita de padrões de URL que o Swagger deve documentar.
API_PATTERNS = [
    path("api/v1/", include("app_auth.urls")),     # string
    path("api/v1/", include("app_core.urls")),     # string
    path("api/v1/", include("app_users.urls")),    # string
    path("api/v1/", include("app_raffles.urls")),  # string
]

schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API",
        default_version="v1",
        description="Endpoints para manipulação do modelo de Usuário nativo do Django e APIs customizadas do projeto.",
    ),
    public=True,
    permission_classes=[IsAuthenticated],
    patterns=API_PATTERNS,
)

# --- DEFINIÇÃO DE URL PATTERNS ---
urlpatterns = [
    # Redireciona a rota raiz ("/") diretamente para o login do Django Admin.
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False), name="root_redirect"),

   # Inclui rotas de auth do projeto (API)
    path("api/v1/auth/", include("app_auth.urls")),  # Mantido — correto

    # Rota customizada de Contato/Suporte dentro do Admin.
    path("admin/contato/", contato_suporte_admin, name="admin_contato"),

    # Inclusão de rotas customizadas para o Dashboard Administrativo.
    path('admin/dashboard/', include('app_dashboard.urls', namespace='app_dashboard')),

    # Rota principal do Django Admin.
    path("admin/", admin.site.urls),

    # seleção de idioma
    path('i18n/', include('django.conf.urls.i18n')),

    # =======================================================
    # 2. ROTAS DE AUTENTICAÇÃO
    # =======================================================
    path("accounts/", include("django.contrib.auth.urls")),
    path("api-auth/", include("rest_framework.urls")),

  
    # =======================================================
    # 3. ROTAS DA API (VERSÃO V1)
    # =======================================================

    #   REDIRECT para swagger
    #   Ele precisa vir ANTES de qualquer include("api/v1/")
    path(
        "api/v1/",
        RedirectView.as_view(pattern_name="schema-swagger-ui", permanent=False),
        name="api-root-redirect",
    ),

    # Inclui as rotas da API normalmente (mantido)
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),
    # app_auth já incluído acima em "api/v1/auth/" — manter ambos não conflita.

    # =======================================================
    # 4. ROTAS DE DOCUMENTAÇÃO (SWAGGER/DRF-YASG)
    # =======================================================

    # Rota para o arquivo JSON/YAML do schema (sem UI).
    re_path(
        r"^api/v1/swagger(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),

    # Rota para a interface gráfica (Swagger UI).
    path(
        "api/v1/swagger/",
        #schema_view.with_ui("swagger", cache_timeout=0),
        schema_view.with_ui("swagger", cache_timeout=0, swagger_ui_parameters={"tagsSorter": None}),
        name="schema-swagger-ui",
    ),
]

# Configuração condicional de arquivos estáticos e de mídia
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
