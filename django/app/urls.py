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
import app_users.urls # <<--- IMPORTADO
import app_raffles.urls


# --- CONFIGURAÇÃO DRF-YASG (SWAGGER/OPENAPI) ---
# Lista explícita de padrões de URL que o Swagger deve documentar.
# É crucial para incluir rotas de função (como o avatar) que estão em 'include()'.
API_PATTERNS = [
    path("api/v1/", include(app_core.urls)),
    path("api/v1/", include(app_users.urls)), # <<--- INCLUSÃO EXPLÍCITA
    path("api/v1/", include(app_raffles.urls)),
]

# Define a view do schema para a documentação da API.
schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API",
        default_version="v1",
        description="Endpoints para manipulação do modelo de Usuário nativo do Django e APIs customizadas do projeto.",
    ),
    public=True,
    # Acesso à documentação (schema) requer que o usuário esteja autenticado.
    permission_classes=[IsAuthenticated],
    # INCLUI O ARGUMENTO 'PATTERNS' QUE FORÇA A INSPEÇÃO DE TODAS AS ROTAS DO SEU API/V1
    patterns=API_PATTERNS,
)

# --- DEFINIÇÃO DE URL PATTERNS ---
urlpatterns = [
    
    # Redireciona a rota raiz ("/") diretamente para o login do Django Admin.
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False), name="root_redirect"),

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
    #
    # Estas rotas permanecem para o roteamento do Django funcionar.
    # =======================================================
    path("api/v1/", include("app_core.urls")),
    path("api/v1/", include("app_users.urls")),
    path("api/v1/", include("app_raffles.urls")),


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
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
]

# Configuração condicional de arquivos estáticos e de mídia
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)