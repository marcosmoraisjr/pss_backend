# pss/urls.py
from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import RedirectView
from django.conf.urls.static import static
from django.conf import settings
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated

# Importa apenas as views existentes
from .views_contact import contato_suporte_admin

# Configuração do Swagger (documentação técnica)
schema_view = get_schema_view(
    openapi.Info(
        title="PSS API",
        default_version="v1",
        description="Porto Seguro da Sorte API",
    ),
    public=True,
    permission_classes=[IsAuthenticated],
)

urlpatterns = [
    # ===== Redireciona a raiz para o painel de login do Django Admin =====
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False)),

    # ===== Página de Contato dentro do Admin =====
    # OBS: Esta rota precisa vir ANTES da rota "admin/" genérica
    path("admin/contato/", contato_suporte_admin, name="admin_contato"),

    # ===== Django Admin =====
    path("admin/", admin.site.urls),

    # ===== Aplicações internas =====
    path("core/", include("app_core.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    path("api-auth/", include("rest_framework.urls")),
    path("api/v1/", include("app_raffles.urls")),

    # ===== Swagger / Documentação Técnica =====
    re_path(
        r"^api/v1/swagger(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),
    path(
        "api/v1/swagger/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
]

# ===== Configuração de arquivos estáticos e mídia =====
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
