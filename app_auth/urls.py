# app_auth/urls.py
"""
Rotas de autenticação / JWT.
Usa swagger_auto_schema para garantir tag "🔐 Autenticação" e inclui Blacklist.
"""
from django.urls import path
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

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

# --- 1. Views de Geração e Verificação (com Swagger) ---

# Login
TokenObtainPairView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="1. Login (Obter Access e Refresh Token)",
    responses={
        200: openapi.Response(
            "Tokens JWT obtidos com sucesso",
            TokenObtainPairView.serializer_class,
        ),
    }
)(TokenObtainPairView.as_view())

# Refresh
TokenRefreshView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="2. Refresh Token (Renovar Access Token)",
    responses={
        200: openapi.Response(
            "Access Token atualizado",
            TokenRefreshView.serializer_class,
        ),
    }
)(TokenRefreshView.as_view())

# Verify
TokenVerifyView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="3. Verificar Validade do Token",
    responses={200: openapi.Response("Token válido")}
)(TokenVerifyView.as_view())

# Register
RegisterView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="4. Cadastro de Novo Usuário (Register)",
)(RegisterView.as_view())

# /me
UsersMeView_decorated = UsersMeView.as_view()

# Logout
TokenBlacklistView_schema = swagger_auto_schema(
    method='post',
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
    responses={200: openapi.Response("Logout bem-sucedido: Refresh token foi invalidado.")}
)(TokenBlacklistView.as_view())

urlpatterns = [
    # Rotas com documentação amigável
    path("login/", TokenObtainPairView_schema, name="auth_login"),
    path("register/", RegisterView_schema, name="auth_register"),
    path("me/", UsersMeView_decorated, name="users_me"),
    path("logout/", TokenBlacklistView_schema, name="auth_logout"),

    # Rotas core do SimpleJWT
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("api/token/blacklist/", TokenBlacklistView.as_view(), name="token_blacklist"),
]

# --- 2. Endpoint opcional: Outstanding Tokens (Admin/Debug) ---
try:
    from rest_framework.views import APIView
    from rest_framework.response import Response
    from rest_framework.permissions import IsAdminUser
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    class OutstandingTokenListView(APIView):
        permission_classes = [IsAdminUser]

        def get(self, request):
            tokens = OutstandingToken.objects.all().values(
                "id", "jti", "user_id", "created_at", "expires_at"
            )
            return Response(list(tokens))

    OutstandingTokenListView_schema = swagger_auto_schema(
        method='get',
        tags=AUTH_TAG,
        operation_summary="6. Listar todos os Tokens Pendentes (Admin/Debug)",
    )(OutstandingTokenListView.as_view())

    urlpatterns += [
        path("token/outstanding/", OutstandingTokenListView_schema, name="token_outstanding"),
    ]
except Exception:
    # Ignora se o pacote token_blacklist não estiver instalado/configurado
    pass
