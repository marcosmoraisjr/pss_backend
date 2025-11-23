# app_auth/views.py (VERSÃO CORRIGIDA - Limpa)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
    TokenBlacklistView,
)
# REMOVER: from drf_yasg.utils import swagger_auto_schema


class AuthTokenObtainPairView(TokenObtainPairView):
    """
    Gera Access Token e Refresh Token a partir de credenciais (username e password) válidas.
    **Use este endpoint para fazer login no sistema.**
    """
    # REMOVER @swagger_auto_schema
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class AuthTokenRefreshView(TokenRefreshView):
    """
    Recebe um Refresh Token válido e retorna um novo Access Token.
    Use este endpoint para renovar sessões sem precisar refazer login.
    """
    # REMOVER @swagger_auto_schema
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class AuthTokenVerifyView(TokenVerifyView):
    """
    Verifica se um Access Token é válido e não expirou.
    Útil para confirmar autenticação do cliente.
    """
    # REMOVER @swagger_auto_schema
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class AuthTokenBlacklistView(TokenBlacklistView):
    """
    Adiciona um Refresh Token à lista de bloqueados, tornando-o inválido.
    **Use este endpoint para logout seguro**, impedindo reutilização.
    """
    # REMOVER @swagger_auto_schema
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)