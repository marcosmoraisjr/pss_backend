from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from rest_framework.permissions import AllowAny
from drf_yasg.utils import swagger_auto_schema

from .serializers import (
    CustomTokenObtainPairSerializer,
    TokenObtainPairRequestSerializer,
    TokenObtainPairResponseSerializer,
    TokenRefreshResponseSerializer,
    TokenVerifyResponseSerializer,
)


class SwaggerTokenObtainPairView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer

    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="loginSession",
        operation_summary="Login com e-mail e senha",
        security=[],
        request_body=TokenObtainPairRequestSerializer,
        responses={200: TokenObtainPairResponseSerializer()},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)



class SwaggerTokenRefreshView(TokenRefreshView):
    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="refreshSession",
        operation_summary="Renovar sessão",
        operation_description="Gera um novo access token usando um refresh token válido.",
        responses={200: TokenRefreshResponseSerializer()},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class SwaggerTokenVerifyView(TokenVerifyView):
    @swagger_auto_schema(
        tags=["Autenticação"],
        operation_id="verifySession",
        operation_summary="Verificar sessão",
        operation_description="Verifica se um access token JWT é válido.",
        responses={200: TokenVerifyResponseSerializer()},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
