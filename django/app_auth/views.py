# app_auth/views.py
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .serializers import UserSerializer

# Tag usada no Swagger
SWAGGER_TAG = ["Autenticação"]


class MeView(APIView):
    """
    GET /api/v1/auth/me/
    Retorna dados do usuário autenticado (Bearer access)
    """
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(tags=SWAGGER_TAG,
                         responses={200: openapi.Response("User", UserSerializer)})
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class LoginAndSetCookieView(APIView):
    """
    POST /api/v1/auth/login-set-cookie/
    Recebe { username, password }.
    Retorna { access } e seta cookie HttpOnly 'pss_refresh' com o refresh token.
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(tags=SWAGGER_TAG,
                         request_body=openapi.Schema(
                             type=openapi.TYPE_OBJECT,
                             properties={
                                 "username": openapi.Schema(type=openapi.TYPE_STRING),
                                 "password": openapi.Schema(type=openapi.TYPE_STRING),
                             }
                         ),
                         responses={200: openapi.Response("OK", openapi.Schema(
                             type=openapi.TYPE_OBJECT,
                             properties={"access": openapi.Schema(type=openapi.TYPE_STRING)}
                         ))}
    )
    def post(self, request):
        serializer = TokenObtainPairSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            return Response({"detail": "Credenciais inválidas."}, status=status.HTTP_401_UNAUTHORIZED)

        tokens = serializer.validated_data
        access = tokens.get("access")
        refresh = tokens.get("refresh")

        cookie_max_age = 60 * 60 * 24 * 30  # 30 dias
        secure = not settings.DEBUG
        samesite = "Lax"

        resp = Response({"access": access}, status=status.HTTP_200_OK)
        resp.set_cookie(
            key="pss_refresh",
            value=refresh,
            httponly=True,
            secure=secure,
            samesite=samesite,
            path="/",
            max_age=cookie_max_age,
        )
        return resp


class LogoutView(APIView):
    """
    POST /api/v1/auth/logout/
    Faz blacklist do refresh token.
    Procura cookie 'pss_refresh' ou aceita {"refresh": "<token>"} no body.
    Remove cookie 'pss_refresh' no response.
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(tags=SWAGGER_TAG,
                         request_body=openapi.Schema(
                             type=openapi.TYPE_OBJECT,
                             properties={
                                 "refresh": openapi.Schema(type=openapi.TYPE_STRING),
                             }
                         ),
                         responses={200: openapi.Response("OK", openapi.Schema(
                             type=openapi.TYPE_OBJECT,
                             properties={"detail": openapi.Schema(type=openapi.TYPE_STRING)}
                         ))}
    )
    def post(self, request):
        refresh_token = request.COOKIES.get("pss_refresh")
        if not refresh_token:
            refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response({"detail": "Refresh token não fornecido (cookie ou body)."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response({"detail": "Token inválido, expirado ou já revogado."},
                            status=status.HTTP_400_BAD_REQUEST)

        resp = Response({"detail": "Logout efetuado."}, status=status.HTTP_200_OK)
        resp.delete_cookie("pss_refresh", path="/")
        return resp


# --- Subclasses para TokenObtainPairView / TokenRefreshView com docs ---
class TokenObtainPairViewWithDocs(TokenObtainPairView):
    """
    Wrapper do TokenObtainPairView (SimpleJWT) com documentação e tag 'Autenticação'
    """
    @swagger_auto_schema(tags=SWAGGER_TAG)
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class TokenRefreshViewWithDocs(TokenRefreshView):
    """
    Wrapper do TokenRefreshView (SimpleJWT) com documentação e tag 'Autenticação'
    """
    @swagger_auto_schema(tags=SWAGGER_TAG)
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
