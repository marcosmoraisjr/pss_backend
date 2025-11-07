# pss/urls.py
from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import RedirectView
from django.conf.urls.static import static
from django.conf import settings
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated


schema_view = get_schema_view(
    openapi.Info(
        title="PSS API",
        default_version="v1",
        description="Porto Seguro da Sorte API",
    ),
    public=True,                              # pode ser True; o controle real é via permission_classes
    permission_classes=[IsAuthenticated],     # exige usuário logado para ver o schema e a UI
)

urlpatterns = [
    # Redireciona raiz para a tela de login do admin (mantive seu padrão)
    path("", RedirectView.as_view(url="/admin/login/?next=/admin/", permanent=False)),

    # Admin
    path("admin/", admin.site.urls),
    path("core/", include("app_core.urls")),

    # >>> Autenticação do Django (login/logout/password reset etc.) <<<
    # Necessário para o template do admin que usa {% url 'password_reset' %}
    path("accounts/", include("django.contrib.auth.urls")),

    # (Opcional) Login/logout do DRF para a Browsable API e ajudar a autenticar no Swagger por sessão
    path("api-auth/", include("rest_framework.urls")),

    # Suas rotas de domínio
    path("api/v1/", include("app_raffles.urls")),

    # Schema cru (JSON/YAML) — protegido por IsAuthenticated
    re_path(
        r"^api/v1/swagger(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),

    # UI do Swagger — protegida por IsAuthenticated
    path(
        "api/v1/swagger/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)