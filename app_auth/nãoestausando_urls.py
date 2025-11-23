# app_auth/urls.py (VERSÃO CORRIGIDA - Com Títulos)
from django.urls import path
from drf_yasg.utils import swagger_auto_schema # <-- Adicionar esta importação!
from .nãoestausando_views import (
    AuthTokenObtainPairView,
    AuthTokenRefreshView,
    AuthTokenVerifyView,
    AuthTokenBlacklistView,
)

urlpatterns = [
    # 1. Login/Obter Token
    path(
        "token/",
        swagger_auto_schema(
            method='post',
            tags=["Autenticação"],
            operation_summary="1. Obter tokens JWT (Access e Refresh) para Login" # <--- TÍTULO FORÇADO
        )(AuthTokenObtainPairView.as_view()),
        name="token_obtain_pair"
    ),

    # 2. Renovar Token
    path(
        "token/refresh/",
        swagger_auto_schema(
            method='post',
            tags=["Autenticação"],
            operation_summary="2. Renovar Access Token (Refresh Session)" # <--- TÍTULO FORÇADO
        )(AuthTokenRefreshView.as_view()),
        name="token_refresh"
    ),

    # 3. Verificar Token
    path(
        "token/verify/",
        swagger_auto_schema(
            method='post',
            tags=["Autenticação"],
            operation_summary="3. Verificar se um Access Token é válido" # <--- TÍTULO FORÇADO
        )(AuthTokenVerifyView.as_view()),
        name="token_verify"
    ),

    # 4. Logout (Blacklist)
    path(
        "token/blacklist/",
        swagger_auto_schema(
            method='post',
            tags=["Autenticação"],
            operation_summary="4. Realizar Logout Seguro (Invalidar Refresh Token)" # <--- TÍTULO FORÇADO
        )(AuthTokenBlacklistView.as_view()),
        name="token_blacklist"
    ),
]