# app/urls.py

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

# Views do dashboard
from app_dashboard.views import dashboard1_view, dashboard2_view

# views de suporte do admin (contato)
from app_users import views_contact as views_contact

# ---------------------------------------------------------------
# Exposição das URLs internas como patterns para o Swagger usar
# ---------------------------------------------------------------
API_PATTERNS = [
    path("api/v1/",   include("app_company.api_urls")),
    path("api/v1/",   include("app_metrics.urls")),
    path("api/v1/",   include("app_core.urls")),
    path("api/v1/",   include("app_users.urls")),
    path("api/v1/",   include("app_raffles.urls")),
    path("api/v1/",   include("app_orders.urls")),
    path("api/v1/",   include("app_auth.urls")),
]

# ---------------------------------------------------------------
# Definição de Tags para o Swagger
# ---------------------------------------------------------------
TAGS = [
    {'name': 'Autenticação', 'description': 'Login, Logout, Tokens.'},
    {'name': 'Usuários', 'description': 'CRUD de usuários e perfis (inclui /me, /avatar).'},
    {'name': 'Grupos', 'description': 'Gerenciamento de grupos de permissão.'},
    {'name': 'Rifas', 'description': 'Criação e gerenciamento de rifas e sorteios.'},
    {'name': 'Bilhetes', 'description': 'Gerenciamento de bilhetes de rifas.'},
    {'name': 'Pedidos', 'description': 'Criação de pedidos (checkout) e reserva de bilhetes.'},
    {'name': 'Pagamentos', 'description': 'Gerenciamento de pagamentos PIX, cartão, etc.'},
    {'name': 'Webhooks', 'description': 'Endpoints para receber notificações de gateways de pagamento.'},
    {'name': 'Documentação', 'description': 'Endpoints do Swagger.'},
    {'name': 'Empresa', 'description': 'Endpoints relacionados à entidade Company (logos, cnpj, whatsapp, etc).'},
]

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

    # rota do formulário de suporte dentro do layout do admin
    path("admin/app_users/suporte/", views_contact.contato_suporte_admin, name="admin_suporte"),

    # Dashboard
    path("admin/app_dashboard/", include("app_dashboard.urls", namespace="app_dashboard")),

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
]

# Inclui todas as rotas de API padronizadas
urlpatterns += API_PATTERNS

# Em DEBUG sirva media (útil para avatars em dev)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)