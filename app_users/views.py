# app_users/views.py (COMPLETO E CORRIGIDO)
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
# Importações do DRF
from rest_framework import viewsets, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView 
# Importações do Swagger
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
# Importações do Django
from django.http import HttpResponse, HttpResponseNotFound, FileResponse
from django.contrib.auth.decorators import login_required 
from django.views.decorators.http import etag
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.urls import reverse
# Importações Locais
# CORREÇÃO: Importa Profile do novo local (app_users.models)
from .models import Profile 
import hashlib, os
from django.db.models.base import Model as Model 

from .serializers import UserSerializer, GroupSerializer

User = get_user_model()


# --- Configuração Swagger para Avatares ---
# Define a resposta esperada, que é um arquivo de imagem (binário)
IMAGE_RESPONSE = {
    '200': openapi.Response(
        description="Retorna a imagem do avatar (image/png ou image/webp).",
        schema=openapi.Schema(type=openapi.TYPE_FILE),
        examples={'image/png': '[Bytes de Imagem]'}
    ),
    '404': openapi.Response(
        description="Imagem padrão não encontrada (se o fallback falhar)."
    )
}
# --- Fim Configuração Swagger ---


def user_avatar_url(user):
    """
    Callable usado pelo Jazzmin (JAZZMIN_SETTINGS['user_avatar']).
    Retorna SEMPRE a URL /users/avatar/me/ (nova localização).
    """
    # ATUALIZAÇÃO: Aponta para a nova localização da rota em app_users
    # Certifique-se que o namespace 'users-avatar-me' ou similar esteja configurado.
    # Assumindo que a nova rota terá o nome 'users-avatar-me' no novo app_users.urls
    return reverse("users-avatar-me")

# --- util: caminho e resposta do fallback ---
def _default_avatar_path() -> str:
    """Retorna o caminho completo para a imagem de avatar padrão."""
    return os.path.join(settings.BASE_DIR, "static", "img", "default_avatar.png")

def _default_avatar_response() -> HttpResponse | HttpResponseNotFound | FileResponse:
    """Retorna a resposta HTTP com a imagem de avatar padrão ou 404."""
    path = _default_avatar_path()
    if os.path.exists(path):
        return FileResponse(open(path, "rb"), content_type="image/png")
    return HttpResponseNotFound("default_avatar.png não encontrado.")


def _etag(request, user_id):
    """
    Função ETag para o avatar por ID de usuário, usada como cache.
    """
    p = Profile.objects.filter(user_id=user_id).only("avatar_bytes").first()
    if not p or not p.avatar_bytes:
        return "default-avatar"
    return hashlib.md5(p.avatar_bytes).hexdigest()


# --- ROTAS DE AVATAR CONVERTIDAS PARA CLASSES APIView ---

# Rota de avatar por ID (Substitui a função users_avatar)
class UsersAvatarView(APIView):
    """
    Retorna o avatar de um usuário pelo ID.
    Requer autenticação.
    """
    permission_classes = [permissions.IsAuthenticated] 

    @swagger_auto_schema(
        tags=["Usuários"], 
        operation_summary="Visualizar o avatar de um usuário por ID.",
        responses=IMAGE_RESPONSE,
        manual_parameters=[
            openapi.Parameter(
                'user_id', 
                openapi.IN_PATH, 
                description="ID do usuário para buscar o avatar.", 
                type=openapi.TYPE_INTEGER
            )
        ]
    )
    @etag(_etag)
    def get(self, request, user_id: int) -> HttpResponse:
        user = get_object_or_404(User, pk=user_id)
        # O related_name 'profile' é usado para buscar o Profile do usuário.
        p = getattr(user, "profile", None)

        if not p or not p.avatar_bytes:
            return _default_avatar_response()

        ct = p.avatar_content_type or "application/octet-stream"
        resp = HttpResponse(p.avatar_bytes, content_type=ct)
        resp["Content-Disposition"] = f'inline; filename="{p.avatar_name or "avatar"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        return resp


# Rota de avatar do usuário logado (Substitui a função users_avatar_me)
class UsersAvatarMeView(APIView):
    """
    Retorna o avatar do usuário atualmente autenticado (eu).
    Requer autenticação.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"], 
        operation_summary="Visualizar o avatar do usuário autenticado (eu).",
        responses=IMAGE_RESPONSE
    )
    def get(self, request) -> HttpResponse:
        prof = getattr(request.user, "profile", None)
        
        if prof and getattr(prof, "avatar_bytes", None):
            ct = prof.avatar_content_type or "application/octet-stream"
            resp = HttpResponse(prof.avatar_bytes, content_type=ct)
            resp["Content-Disposition"] = f'inline; filename="{prof.avatar_name or "avatar"}"'
            resp["Cache-Control"] = "max-age=3600, public"
            try:
                # Lógica ETag/Cache-Control
                resp["ETag"] = hashlib.md5(prof.avatar_bytes).hexdigest()
            except Exception:
                pass
            return resp

        return _default_avatar_response()


# --- ViewSets DRF (Conteúdo Original) ---

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Permissão personalizada: apenas admins podem criar/editar/deletar,
    usuários autenticados conseguem visualizar (GET).
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_authenticated and request.user.is_staff


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet completo para o model User.
    """
    queryset = User.objects.all().order_by("id")
    serializer_class = UserSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["username", "email", "first_name", "last_name"]
    ordering_fields = ["id", "username", "date_joined"]
    ordering = ["id"]

    @swagger_auto_schema(tags=["Usuários"])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAdminUser])
    @swagger_auto_schema(tags=["Usuários"])
    def set_password(self, request, pk=None):
        user = self.get_object()
        password = request.data.get("password")
        if not password:
            return Response({"detail": "Informe a senha no campo 'password'."}, status=400)
        user.set_password(password)
        user.save()
        return Response({"detail": "Senha atualizada com sucesso."})


class GroupViewSet(viewsets.ModelViewSet):
    """
    ViewSet para Group do Django.
    """
    queryset = Group.objects.all().order_by("id")
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["id", "name"]
    ordering = ["id"]

    @swagger_auto_schema(tags=["Grupos"])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)