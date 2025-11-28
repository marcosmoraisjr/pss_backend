from typing import Any
import re

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist

from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from rest_framework_simplejwt.serializers import (
    TokenVerifySerializer,
    TokenBlacklistSerializer,
)
from rest_framework_simplejwt.tokens import UntypedToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework_simplejwt.settings import api_settings as jwt_settings

from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError
from app_auth.serializers import (
    AuthSessionSerializer,
    CustomTokenObtainPairSerializer,
    CustomTokenRefreshSerializer,
    build_auth_session_for_user,
)
from .auth import CompositeAuthentication

from app_users.serializers import UserResponseSerializer, UserWriteSerializer
from app_users.models import UserProfile

User = get_user_model()


class AuthViewSet(viewsets.ViewSet):

    authentication_classes = [CompositeAuthentication]
    permission_classes = [AllowAny]

    def get_permissions(self):
        if getattr(self, "action", None) in ("me", "logout"):
            return [IsAuthenticated()]
        return [permission() for permission in self.permission_classes]


    @swagger_auto_schema(
        method="post",
        operation_id="authLogin",
        operation_summary="Login (obter Access e Refresh)",
        operation_description=(
            "Realiza login com credenciais do usuário e retorna o par de tokens JWT.\n\n"
            "**Exemplo de payload**:\n"
            "```json\n"
            "{\n"
            '  "email": "user@exemplo.com",\n'
            '  "password": "senha123"\n'
            "}\n"
            "```"
        ),
        tags=["Autenticação"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "email": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="E-mail do usuário.",
                ),
                "password": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Senha do usuário.",
                ),
            },
            required=["email", "password"],
        ),
        responses={
            200: openapi.Response(
                description="Sessao iniciada com sucesso.",
                schema=AuthSessionSerializer,
            ),
            401: openapi.Response(
                description="Credenciais invalidas.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="login")
    def login(self, request: Request) -> Response:
        serializer = CustomTokenObtainPairSerializer(data=request.data)

        if not serializer.is_valid():
            raise HttpError.unauthorized(
                message="Credenciais inválidas",
                code="invalid_credentials",
                details=serializer.errors,
            )

        payload = {
            **serializer.validated_data,
            "user": UserResponseSerializer(serializer.user).data,
        }

        out = AuthSessionSerializer(payload)
        return Response(out.data, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        method="post",
        operation_id="authRefresh",
        operation_summary="Refresh do token de acesso",
        operation_description=(
            "Recebe um **refresh token** válido e retorna um novo **access token**.\n\n"
            "**Exemplo de payload**:\n"
            "```json\n"
            "{\n"
            '  "refresh": "<refresh_token_aqui>"\n'
            "}\n"
            "```"
        ),
        tags=["Autenticação"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "refresh": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Refresh token JWT.",
                ),
            },
            required=["refresh"],
        ),
        responses={
    200: openapi.Response(
        description="Novo access token gerado com sucesso.",
        schema=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "access": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Novo token de acesso (JWT).",
                ),
                "access_expires_at": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    format="date-time",
                    description="Data/hora de expiração do novo access token.",
                ),
                "refresh_expires_at": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    format="date-time",
                    description="Data/hora de expiração do refresh token ainda válido.",
                ),
            },
            required=["access", "access_expires_at", "refresh_expires_at"],
        ),
    ),

            401: openapi.Response(
                description="Refresh token inválido ou expirado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="refresh")
    def refresh(self, request: Request) -> Response:
        serializer = CustomTokenRefreshSerializer(data=request.data)

        if not serializer.is_valid():
            raise HttpError.unauthorized(
                message="Refresh token inválido ou expirado",
                code="invalid_refresh_token",
                details=serializer.errors,
            )

        return Response(serializer.validated_data, status=status.HTTP_200_OK)



    @swagger_auto_schema(
        method="post",
        operation_id="authVerify",
        operation_summary="Verificar token e obter dados da sessão",
        operation_description=(
            "Verifica se um token JWT (access ou refresh) é válido e retorna os dados "
            "do usuário associados ao token.\n\n"
            "**Exemplo de payload**:\n"
            "```json\n"
            "{\n"
            '  "token": "<token_aqui>"\n'
            "}\n"
            "```"
        ),
        tags=["Autenticação"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "token": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Token JWT a ser verificado.",
                ),
            },
            required=["token"],
        ),
        responses={
            200: openapi.Response(
                description="Token válido. Dados da sessão retornados.",
                schema=UserResponseSerializer,
            ),
            401: openapi.Response(
                description="Token inválido ou expirado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="verify")
    def verify(self, request: Request) -> Response:
        serializer = TokenVerifySerializer(data=request.data)

        if not serializer.is_valid():
            raise HttpError.unauthorized(
                message="Token inválido ou expirado",
                code="invalid_token",
                details=serializer.errors,
            )

        token_str = request.data.get("token")

        try:
            token_obj = UntypedToken(token_str) 
            user_id_claim = jwt_settings.USER_ID_CLAIM  
            user_id = token_obj[user_id_claim]
        except (TokenError, InvalidToken, KeyError) as exc:
            raise HttpError.unauthorized(
                message="Token inválido ou expirado",
                code="invalid_token",
                details={"error": str(exc)},
            )

        try:
            user = User.objects.get(pk=user_id)
        except ObjectDoesNotExist:
            raise HttpError.unauthorized(
                message="Usuário associado ao token não encontrado",
                code="user_not_found",
                details={"user_id": str(user_id)},
            )

        out = UserResponseSerializer(user)
        return Response(out.data, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        method="post",
        operation_id="authLogout",
        operation_summary="Logout (blacklist do refresh token)",
        operation_description=(
            "Adiciona o **refresh token** à blacklist, efetivamente realizando logout.\n\n"
            "**Exemplo de payload**:\n"
            "```json\n"
            "{\n"
            '  "refresh": "<refresh_token_aqui>"\n'
            "}\n"
            "```"
        ),
        tags=["Autenticação"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "refresh": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Refresh token a ser invalidado.",
                ),
            },
            required=["refresh"],
        ),
        responses={
            205: openapi.Response(
                description="Refresh token invalidado com sucesso.",
            ),
            401: openapi.Response(
                description="Refresh token inválido.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="logout")
    def logout(self, request: Request) -> Response:
        serializer = TokenBlacklistSerializer(data=request.data)

        if not serializer.is_valid():
            raise HttpError.unauthorized(
                message="Refresh token inválido",
                code="invalid_refresh_token",
                details=serializer.errors,
            )

        serializer.save()
        return Response(status=status.HTTP_205_RESET_CONTENT)


    @swagger_auto_schema(
        method="post",
        operation_id="authRegister",
        operation_summary="Registro de usuário",
        operation_description=(
            "Cria um novo usuário no sistema usando o modelo padrão do Django.\n\n"
            "Campos principais (User padrão):\n"
            "- `username` (obrigatório)\n"
            "- `email` (obrigatório)\n"
            "- `password` (obrigatório, write_only)\n"
            "- `first_name` (opcional)\n"
            "- `last_name` (opcional)\n"
        ),
        tags=["Autenticação"],
        request_body=UserWriteSerializer,
        responses={
            201: openapi.Response(
                description="Usuario criado com sucesso e autenticado.",
                schema=AuthSessionSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação dos dados de registro.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="register")
    def register(self, request: Request) -> Response:
        serializer = UserWriteSerializer(data=request.data)
        serializer.is_valid()

        errors = dict(serializer.errors)

        username = serializer.validated_data.get("username") or request.data.get("username")
        if username and "username" not in errors:
            if User.objects.filter(username=username).exists():
                errors.setdefault("username", []).append("Username já está em uso.")

        email = serializer.validated_data.get("email") or request.data.get("email")
        if email and "email" not in errors:
            if User.objects.filter(email=email).exists():
                errors.setdefault("email", []).append("Este Email já está em uso.")

        cpf_raw = serializer.validated_data.get("cpf") or request.data.get("cpf")
        if cpf_raw and "cpf" not in errors:
            cpf_digits = re.sub(r"\D", "", cpf_raw)
            if UserProfile.objects.filter(cpf=cpf_digits).exists():
                errors.setdefault("cpf", []).append("CPF já está em uso.")

        if errors:
            raise HttpError.bad_request(
                message="Erro de validacao ao registrar usuario",
                code="invalid_user_data",
                details=errors,
            )

        user = serializer.save()

        session = build_auth_session_for_user(user)
        payload = {
            **session,
            "user": UserResponseSerializer(user).data,
        }

        out = AuthSessionSerializer(payload)
        return Response(out.data, status=status.HTTP_201_CREATED)


    @swagger_auto_schema(
        method="get",
        operation_id="authMe",
        operation_summary="Dados do usuário autenticado",
        operation_description=(
            "Retorna as informações do usuário atualmente autenticado "
            "usando o serializer do usuário.\n\n"
            "Requer envio de **Authorization: Bearer &lt;access_token&gt;** "
            "ou sessão autenticada."
        ),
        tags=["Autenticação"],
        responses={
            200: openapi.Response(
                description="Dados do usuário retornados com sucesso.",
                schema=UserResponseSerializer,
            ),
            401: openapi.Response(
                description="Usuário não autenticado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request: Request) -> Response:
        user = request.user

        if not user or not user.is_authenticated:
            raise HttpError.unauthorized(
                message="Usuário não autenticado",
                code="not_authenticated",
                details={},
            )

        serializer = UserResponseSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)
