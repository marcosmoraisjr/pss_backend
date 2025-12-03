from typing import Any
from datetime import datetime, timezone as dt_timezone

import logging
from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist

from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from rest_framework_simplejwt.serializers import TokenVerifySerializer
from rest_framework_simplejwt.tokens import AccessToken, UntypedToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework_simplejwt.settings import api_settings as jwt_settings

from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError
from app_auth.serializers import (
    AuthSessionSerializer,
    CustomTokenObtainPairSerializer,
    RegisterUserSerializer,
)
from .auth import CompositeAuthentication

from app_users.serializers import UserReadSerializer, UserSerializer  

User = get_user_model()
logger = logging.getLogger(__name__)


class AuthViewSet(viewsets.ViewSet):

    authentication_classes = [CompositeAuthentication]
    permission_classes = [AllowAny]

    def get_permissions(self):
        if getattr(self, "action", None) in ("me",):
            return [IsAuthenticated()]
        return [permission() for permission in self.permission_classes]


    @swagger_auto_schema(
        method="post",
        operation_id="authLogin",
        operation_summary="Login (obter Access Token)",
        operation_description=(
            "Realiza login com credenciais do usuário e retorna apenas o **access token** JWT.\n\n"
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
                description="Token gerado com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "access": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            description="Token de acesso (JWT).",
                        ),
                        "access_expires_at": openapi.Schema(
                            type=openapi.TYPE_STRING,
                            format="date-time",
                            description="Data/hora de expiração do access token (ISO 8601).",
                        ),
                    },
                    required=["access", "access_expires_at"],
                ),
            ),
            401: openapi.Response(
                description="Credenciais inválidas.",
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

        return Response(serializer.validated_data, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        method="post",
        operation_id="authVerify",
        operation_summary="Verificar token de acesso e obter dados da sessão",
        operation_description=(
            "Verifica se um token JWT de acesso é válido e retorna os dados "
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
                schema=UserSerializer,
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

        out = UserSerializer(user)
        return Response(out.data, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        method="post",
        operation_id="authRegister",
        operation_summary="Registro de usuário (já retorna Access Token)",
        operation_description=(
            "Cria um novo usuário no sistema e já devolve um access token para "
            "mantê-lo logado após o cadastro.\n\n"
            "Campos obrigatórios:\n"
            "- `email`\n"
            "- `first_name`\n"
            "- `last_name`\n"
            "- `password`\n\n"
            "O campo `username` é gerado automaticamente a partir do e-mail."
        ),
        tags=["Autenticação"],
        request_body=RegisterUserSerializer,
        responses={
            201: openapi.Response(
                description="Usuário criado e autenticado com sucesso.",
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
        serializer = RegisterUserSerializer(data=request.data)

        if not serializer.is_valid():
            raise HttpError.bad_request(
                message="Erro de validacao ao registrar usuario",
                code="invalid_user_data",
                details=serializer.errors,
            )

        try:
            user = serializer.save()
            access_token = AccessToken.for_user(user)
            access_exp = datetime.fromtimestamp(access_token["exp"], tz=dt_timezone.utc)
        except Exception as exc:  # noqa: B902
            logger.exception("Erro ao gerar token no registro")
            raise HttpError.internal(
                message="Erro ao autenticar usuario apos o registro",
                code="register_token_error",
                details={"error": str(exc)},
            )

        response_data = {
            "access": str(access_token),
            "access_expires_at": access_exp.isoformat(),
            "user": UserSerializer(user).data,
        }

        return Response(response_data, status=status.HTTP_201_CREATED)



    @swagger_auto_schema(
        method="get",
        operation_id="authMe",
        operation_summary="Dados do usuário autenticado",
        security=[{"Bearer": []}], 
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
                schema=UserReadSerializer,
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

        serializer = UserReadSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)
