from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from rest_framework_simplejwt.serializers import TokenVerifySerializer
from rest_framework_simplejwt.tokens import UntypedToken, RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from rest_framework_simplejwt.settings import api_settings as jwt_settings

from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError
from .auth import CompositeAuthentication
from .serializers import LoginSerializer, LoginResponseSerializer

from app_users.serializers import UserSerializer, UserResponseSerializer  

User = get_user_model()


class AuthViewSet(viewsets.ViewSet):

    authentication_classes = [CompositeAuthentication]
    permission_classes = [AllowAny]

    def get_permissions(self):
        if getattr(self, "action", None) == "me":
            return [IsAuthenticated()]
        return [permission() for permission in self.permission_classes]


    @swagger_auto_schema(
        method="post",
        operation_id="authVerify",
        operation_summary="Verificar token e obter dados da sessão",
        operation_description=(
            "Verifica se um token JWT é válido e retorna os dados "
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
        token_serializer = TokenVerifySerializer(data=request.data)

        if not token_serializer.is_valid():
            raise HttpError.unauthorized(
                message="Token inválido ou expirado",
                code="invalid_token",
                details=token_serializer.errors,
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
        operation_id="authRegister",
        operation_summary="Registro de usuário",
        operation_description=(
            "Cria um novo usuário no sistema usando o modelo padrão do Django.\n\n"
            "Campos principais (User padrão):\n"
            "- `username` (obrigatório)\n"
            "- `email` (obrigatório)\n"
            "- `password` (obrigatório, write_only)\n"
            "- `first_name` (opcional)\n"
            "- `last_name` (opcional)\n\n"
            "Retorna o token de acesso, data de expiração e dados do usuário."
        ),
        tags=["Autenticação"],
        request_body=UserSerializer,
        responses={
            201: openapi.Response(
                description="Usuário criado com sucesso.",
                schema=LoginResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação dos dados de registro.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="register")
    def register(self, request: Request) -> Response:
        serializer = UserSerializer(data=request.data)
        if not serializer.is_valid():
            raise HttpError.bad_request(
                message="Erro de validação ao registrar usuário",
                code="invalid_user_data",
                details=serializer.errors,
            )

        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        access_token_expires_at = timezone.now() + jwt_settings.ACCESS_TOKEN_LIFETIME

        user_data = UserResponseSerializer(user).data

        return Response(
            {
                "access_token": access_token,
                "access_token_expires_at": access_token_expires_at,
                "user": user_data,
            },
            status=status.HTTP_201_CREATED,
        )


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


    @swagger_auto_schema(
        method="post",
        operation_id="authLogin",
        operation_summary="Login com email e senha",
        operation_description=(
            "Autentica o usuário usando email e senha.\n\n"
            "**Exemplo de payload**:\n"
            "```json\n"
            "{\n"
            '  "email": "usuario@email.com",\n'
            '  "password": "sua_senha"\n'
            "}\n"
            "```\n\n"
            "Retorna o token de acesso, data de expiração e dados do usuário."
        ),
        tags=["Autenticação"],
        request_body=LoginSerializer,
        responses={
            200: openapi.Response(
                description="Login realizado com sucesso.",
                schema=LoginResponseSerializer,
            ),
            400: openapi.Response(
                description="Dados de login inválidos.",
                schema=ErrorResponseSerializer,
            ),
            401: openapi.Response(
                description="Credenciais inválidas.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["post"], url_path="login")
    def login(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            raise HttpError.bad_request(
                message="Dados de login inválidos",
                code="invalid_login_data",
                details=serializer.errors,
            )

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise HttpError.unauthorized(
                message="Credenciais inválidas",
                code="invalid_credentials",
                details={},
            )

        if not user.check_password(password):
            raise HttpError.unauthorized(
                message="Credenciais inválidas",
                code="invalid_credentials",
                details={},
            )

        if not user.is_active:
            raise HttpError.unauthorized(
                message="Usuário inativo",
                code="user_inactive",
                details={},
            )

        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)

        access_token_expires_at = timezone.now() + jwt_settings.ACCESS_TOKEN_LIFETIME

        user_data = UserResponseSerializer(user).data

        return Response(
            {
                "access_token": access_token,
                "access_token_expires_at": access_token_expires_at,
                "user": user_data,
            },
            status=status.HTTP_200_OK,
        )
