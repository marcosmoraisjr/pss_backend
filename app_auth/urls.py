# app_auth/urls.py (COMPLETO E CORRIGIDO)
"""
Rotas de autenticação / JWT.
Usa swagger_auto_schema para garantir tag "🔐 Autenticação" e inclui Blacklist.
"""

from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

# NOVO: Importa a view de registro
from .views import RegisterView

# 🚨 IMPORT NECESSÁRIO: Importa a view de dados do usuário (UsersMeView)
# Esta view deve estar definida em app_users/views.py
from app_users.views import UsersMeView 

# IMPORTS ESSENCIAIS para Swagger
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

# TAG PADRÃO
AUTH_TAG = ["🔐 Autenticação"]

# --- 1. Views de Geração e Verificação (Com Schema) ---

# Login (TokenObtainPairView) -> Mapeado para 'login/'
TokenObtainPairView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="1. Login (Obter Access e Refresh Token)", # ✅ CORRIGIDO
    responses={
        200: openapi.Response("Tokens JWT obtidos com sucesso", TokenObtainPairView.serializer_class),
    }
)(TokenObtainPairView.as_view())

# Refresh Token
TokenRefreshView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="2. Refresh Token (Renovar Access Token)", # ✅ CORRIGIDO
    responses={
        200: openapi.Response("Access Token atualizado", TokenRefreshView.serializer_class),
    }
)(TokenRefreshView.as_view())

# Verify Token
TokenVerifyView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="3. Verificar Validade do Access Token", # ✅ CORRIGIDO
    responses={
        200: openapi.Response("Token válido"),
    }
)(TokenVerifyView.as_view())

# Register (NOVO)
RegisterView_schema = swagger_auto_schema(
    method='post',
    tags=AUTH_TAG,
    operation_summary="4. Cadastro de Novo Usuário (Register)",
)(RegisterView.as_view())


# ✅ ROTA /me/: Usando a view diretamente para evitar o erro de dupla decoração.
# (UsersMeView deve ser decorada em app_users/views.py)
UsersMeView_decorated = UsersMeView.as_view()


urlpatterns = [
    # Rotas de acesso:
    path("login/", TokenObtainPairView_schema, name="token_obtain_pair"),
    path("register/", RegisterView_schema, name="register"),
    path("me/", UsersMeView_decorated, name="users_me"), # 👈 ROTA /me/ ADICIONADA
    
    # Rotas JWT core (mantidas em /token/):
    path("token/refresh/", TokenRefreshView_schema, name="token_refresh"),
    path("token/verify/", TokenVerifyView_schema, name="token_verify"),
]

# --- 2. Endpoints de Blacklist (Logout) ---
try:
    from rest_framework_simplejwt.token_blacklist.views import (
        BlacklistView,
        OutstandingTokenListView,
    )

    # Logout (BlacklistView) -> Mapeado para 'logout/'
    BlacklistView_schema = swagger_auto_schema(
        method='post',
        tags=AUTH_TAG,
        operation_summary="5. Logout (Blacklist de Refresh Token)",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={'refresh': openapi.Schema(type=openapi.TYPE_STRING, description="O Refresh Token a ser invalidado.")},
            required=['refresh']
        ),
        responses={
            200: openapi.Response("Logout bem-sucedido: Refresh token foi invalidado."),
        }
    )(BlacklistView.as_view())

    # Outstanding Tokens (Manutenção)
    OutstandingTokenListView_schema = swagger_auto_schema(
        method='get',
        tags=AUTH_TAG,
        operation_summary="6. Listar todos os Tokens Pendentes (Admin/Debug)",
    )(OutstandingTokenListView.as_view())
    
    urlpatterns += [
        path("logout/", BlacklistView_schema, name="token_blacklist"),
        path("token/outstanding/", OutstandingTokenListView_schema, name="token_outstanding"),
    ]
except Exception:
    # Ignora se o pacote token_blacklist não estiver instalado/configurado
    pass