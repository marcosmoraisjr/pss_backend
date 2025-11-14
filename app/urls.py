# -*- coding: utf-8 -*-
#
# Arquivo de configuração de URLs (rotas) principal do projeto.
# Este arquivo gerencia rotas do Django Admin, Views customizadas e Endpoints da API (DRF).

# --- IMPORTS PADRÃO DO DJANGO ---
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
from .views_contact import contato_suporte_admin
from .views import admin_dashboard_view, dashboard_metrics # Views importadas, mesmo que não usadas diretamente em urlpatterns.

# --- CONFIGURAÇÃO DRF-YASG (SWAGGER/OPENAPI) ---
# Define a view do schema para a documentação da API.
schema_view = get_schema_view(
    openapi.Info(
        title="Porto Seguro da Sorte API", # Nome da sua API
        default_version="v1",
        description="Endpoints para manipulação do modelo de Usuário nativo do Django e APIs customizadas do projeto.",
    ),
    public=True,
    # Acesso à documentação (schema) requer que o usuário esteja autenticado.
    permission_classes=[IsAuthenticated],
)

# --- DEFINIÇÃO DE URL PATTERNS ---
urlpatterns = [
    
    # Redireciona a rota raiz ("/") diretamente para o login do Django Admin.
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False), name="root_redirect"),

    # Rota customizada de Contato/Suporte dentro do Admin.
    # Deve ser definida antes da rota genérica 'admin/'.
    path("admin/contato/", contato_suporte_admin, name="admin_contato"),

    # Inclusão de rotas customizadas para o Dashboard Administrativo.
    path('admin/dashboard/', include('app_dashboard.urls', namespace='app_dashboard')),

    # Rota principal do Django Admin (deve ser a última rota da seção Admin).
    path("admin/", admin.site.urls),

    # =======================================================
    # 2. ROTAS DE AUTENTICAÇÃO
    # =======================================================

    # Rotas de autenticação padrão do Django (ex: /accounts/login/, /accounts/logout/, etc.).
    path("accounts/", include("django.contrib.auth.urls")),

    # Rotas do Rest Framework para autenticação (útil para a Browsable API, ex: /api-auth/login/).
    path("api-auth/", include("rest_framework.urls")),


    # =======================================================
    # 3. ROTAS DA API (VERSÃO V1) - Ordenadas para o Swagger
    #
    # A ordem dos includes aqui define a ordem no Swagger UI:
    # 1. app_core (hello)
    # 2. app_users (users, groups)
    # 3. app_raffles (rifas, numeros)
    # =======================================================

    # 1. Core API (Geral / Health Check / 'hello/') - Antiga rota '/core/' agora sob /api/v1/
    path("api/v1/", include("app_core.urls")),

    # 2. Usuários e Autenticação ('users/', 'groups/')
    path("api/v1/", include("app_users.urls")),

    # 3. Loterias ('rifas/', 'numeros/')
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
# Serve arquivos de mídia (uploads) apenas quando o Django está em modo DEBUG (desenvolvimento).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)