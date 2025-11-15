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
from .models import Avatar # 🚨 CORREÇÃO: Importa Avatar (e não Profile)
import hashlib, os
from django.db.models.base import Model as Model 

from .serializers import UserSerializer, GroupSerializer

User = get_user_model()


# --- Configuração Swagger para Avatares ---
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


def user_avatar_url(user):
    return reverse("users-avatar-me")

# --- util: caminho e resposta do fallback ---
def _default_avatar_path() -> str:
    return os.path.join(settings.BASE_DIR, "static", "img", "default_avatar.png")

def _default_avatar_response() -> HttpResponse | HttpResponseNotFound | FileResponse:
    path = _default_avatar_path()
    if os.path.exists(path):
        return FileResponse(open(path, "rb"), content_type="image/png")
    return HttpResponseNotFound("default_avatar.png não encontrado.")


def _etag(request, user_id):
    # 🚨 CORREÇÃO: Busca no modelo Avatar
    p = Avatar.objects.filter(user_id=user_id).only("avatar_bytes").first()
    if not p or not p.avatar_bytes:
        return "default-avatar"
    return hashlib.md5(p.avatar_bytes).hexdigest()


# --- ROTAS DE AVATAR CONVERTIDAS PARA CLASSES APIView ---

class UsersAvatarView(APIView):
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
        # 🚨 CORREÇÃO: Acessa pelo related_name 'avatar'
        p = getattr(user, "avatar", None)

        if not p or not p.avatar_bytes:
            return _default_avatar_response()

        ct = p.avatar_content_type or "application/octet-stream"
        resp = HttpResponse(p.avatar_bytes, content_type=ct)
        resp["Content-Disposition"] = f'inline; filename="{p.avatar_name or "avatar"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        return resp


class UsersAvatarMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"], 
        operation_summary="Visualizar o avatar do usuário autenticado (eu).",
        responses=IMAGE_RESPONSE
    )
    def get(self, request) -> HttpResponse:
        # 🚨 CORREÇÃO: Acessa pelo related_name 'avatar'
        prof = getattr(request.user, "avatar", None)
        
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


# --- ViewSets DRF (Conteúdo Original Mantido) ---

class IsAdminOrReadOnly(permissions.BasePermission):
# ... (código IsAdminOrReadOnly)
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_authenticated and request.user.is_staff

class UserViewSet(viewsets.ModelViewSet):
# ... (código UserViewSet)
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
# ... (código GroupViewSet)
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