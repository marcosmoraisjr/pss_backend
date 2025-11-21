from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from drf_yasg.utils import swagger_auto_schema

from .serializers import LogoutResponseSerializer, UserMeSerializer


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="Logout",
        operation_summary="Logout",
        operation_description="Faz logout invalidando o refresh token enviado no corpo da requisição.",
        responses={200: LogoutResponseSerializer()},
    )
    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response({"detail": "Refresh token obrigatório."}, status=400)

        try:
            token = RefreshToken(refresh)
            token.blacklist()
        except Exception:
            return Response({"detail": "Refresh token inválido."}, status=400)

        return Response({"detail": "Logout realizado."}, status=200)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="Me",
        operation_summary="Me",
        operation_description="Retorna as principais informações do usuário autenticado.",
        responses={200: UserMeSerializer()},
    )
    def get(self, request):
        serializer = UserMeSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

