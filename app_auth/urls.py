# app_auth/urls.py
"""
Rotas de autenticação / JWT.
Usa swagger_auto_schema para garantir tag "🔐 Autenticação" e inclui Blacklist.
"""
from django.urls import path
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .views import CustomTokenRefreshView

from rest_framework_simplejwt.views import (
    TokenObtainPairView,   # login (gera access + refresh)
    TokenRefreshView,      # renova o access com o refresh
    TokenVerifyView,       # verifica validade de um token
    TokenBlacklistView,    # logout (blacklist do refresh token)
)

# NOVO: Importa a view de registro
from .views import RegisterView

# IMPORT NECESSÁRIO: view de dados do usuário
from app_users.views import UsersMeView

# TAG PADRÃO
AUTH_TAG = ["🔐 Autenticação"]

# --- 1. Views customizadas com Swagger ---

class CustomTokenObtainPairView(TokenObtainPairView):
    @swagger_auto_schema(
        tags=AUTH_TAG,
        operation_summary="1. Login (Obter Access e Refresh Token)",
        responses={
            200: openapi.Response(
                "Tokens JWT obtidos com sucesso",
                TokenObtainPairView.serializer_class,
            ),
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class CustomTokenRefreshView(TokenRefreshView):
    @swagger_auto_schema(
        tags=AUTH_TAG,
        operation_summary="2. Refresh Token (Renovar Access Token)",
        responses={
            200: openapi.Response(
                "Access Token atualizado",
                TokenRefreshView.serializer_class,
            ),
        },
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class CustomTokenVerifyView(TokenVerifyView):
    @swagger_auto_schema(
        tags=AUTH_TAG,
        operation_summary="3. Verificar Validade do Token",
        responses={200: openapi.Response("Token válido")},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class CustomRegisterView(RegisterView):
    @swagger_auto_schema(
        tags=AUTH_TAG,
        operation_summary="4. Cadastro de Novo Usuário (Register)",
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class CustomTokenBlacklistView(TokenBlacklistView):
    @swagger_auto_schema(
        tags=AUTH_TAG,
        operation_summary="5. Logout (Blacklist de Refresh Token)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'refresh': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="O Refresh Token a ser invalidado."
                )
            },
            required=['refresh']
        ),
        responses={200: openapi.Response("Logout bem-sucedido: Refresh token foi invalidado.")},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


# --- 2. URL patterns ---
urlpatterns = [
    # Rotas com documentação amigável
    path("login/", CustomTokenObtainPairView.as_view(), name="auth_login"),
    path("register/", CustomRegisterView.as_view(), name="auth_register"),
    path("me/", UsersMeView.as_view(), name="users_me"),
    path("logout/", CustomTokenBlacklistView.as_view(), name="auth_logout"),
    path("refresh/", CustomTokenRefreshView.as_view(), name="auth_refresh"),
    path("verify/", CustomTokenVerifyView.as_view(), name="auth_verify"),

    # Rotas core do SimpleJWT (mantidas para compatibilidade)
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("api/token/blacklist/", TokenBlacklistView.as_view(), name="token_blacklist"),
]

# --- 3. Endpoint opcional: Outstanding Tokens (Admin/Debug) ---
try:
    from rest_framework.views import APIView
    from rest_framework.response import Response
    from rest_framework.permissions import IsAdminUser
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    class OutstandingTokenListView(APIView):
        permission_classes = [IsAdminUser]

        @swagger_auto_schema(
            tags=AUTH_TAG,
            operation_summary="6. Listar todos os Tokens Pendentes (Admin/Debug)",
        )
        def get(self, request):
            tokens = OutstandingToken.objects.all().values(
                "id", "jti", "user_id", "created_at", "expires_at"
            )
            return Response(list(tokens))

    urlpatterns += [
        path("token/outstanding/", OutstandingTokenListView.as_view(), name="token_outstanding"),
    ]
except Exception:
    # Ignora se o pacote token_blacklist não estiver instalado/configurado
    pass
