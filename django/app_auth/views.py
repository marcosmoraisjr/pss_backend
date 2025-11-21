from datetime import datetime, timezone

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from drf_yasg.utils import swagger_auto_schema

from app_core.errors.http_error import httpError

from .serializers import (
    LogoutResponseSerializer,
    RegisterResponseSerializer,
    RegisterSerializer,
    UserMeSerializer,
)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="Logout",
        operation_summary="Encerrar sessão",
        operation_description="Invalida o refresh token informado e encerra a sessão JWT do usuário.",
        responses={200: LogoutResponseSerializer()},
    )
    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            raise httpError.bad_request("Refresh token obrigatório.")

        try:
            token = RefreshToken(refresh)
            token.blacklist()
        except Exception:
            raise httpError.bad_request("Refresh token inválido.")

        return Response({"detail": "Logout realizado."}, status=200)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="Me",
        operation_summary="Buscar usuário autenticado",
        operation_description="Retorna os dados do usuário que está autenticado com o token atual.",
        responses={200: UserMeSerializer()},
    )
    def get(self, request):
        serializer = UserMeSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="Register",
        operation_summary="Cadastro",
        request_body=RegisterSerializer,
        responses={201: RegisterResponseSerializer()},
        security=[],
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        session = {
            "access_token": str(access),
            "refresh_token": str(refresh),
            "access_token_expires_at": datetime.fromtimestamp(access["exp"], tz=timezone.utc).isoformat(),
            "refresh_token_expires_at": datetime.fromtimestamp(refresh["exp"], tz=timezone.utc).isoformat(),
        }

        return Response(
            {
                "user": UserMeSerializer(user).data,
                "session": session,
            },
            status=status.HTTP_201_CREATED,
        )

