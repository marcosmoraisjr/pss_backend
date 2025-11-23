# app_users/views.py
import hashlib
import os
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404

from rest_framework import permissions, viewsets, status
from rest_framework.authentication import BasicAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .models import Avatar
from .serializers import UserSerializer, GroupSerializer


User = get_user_model()


# =====================================================================
# CAMINHO DO AVATAR PADRÃO — USAR SEMPRE ESTE
# =====================================================================
def _default_avatar_path():
    """
    Retorna o path absoluto do avatar padrão.
    Certifique-se de que o caminho 'static/img/avatar_default.png' está correto.
    """
    base = getattr(settings, "BASE_DIR", None) or os.getcwd()
    return os.path.join(base, "static", "img", "avatar_default.png")


def _default_avatar_response():
    """
    Sempre retorna avatar_default.png ou 204 No Content (se não encontrar a imagem padrão).
    Retorna HttpResponse com conteúdo em memória para que testes possam acessar response.content.
    """
    path = _default_avatar_path()

    if not os.path.exists(path):
        return HttpResponse(status=204)  # 204 No Content

    with open(path, "rb") as f:
        data = f.read()

    resp = HttpResponse(data, content_type="image/png")
    resp["Content-Length"] = str(len(data))
    resp["Content-Disposition"] = 'inline; filename="avatar_default.png"'
    resp["Cache-Control"] = "max-age=3600, public"
    resp["ETag"] = hashlib.md5(data).hexdigest()
    return resp


# =====================================================================
# Ajudantes de ETag
# =====================================================================
def _etag_for_bytes(b: bytes) -> str:
    try:
        return hashlib.md5(b).hexdigest()
    except Exception:
        return "no-etag"


# =====================================================================
# VIEWSETs
# =====================================================================
class UserViewSet(viewsets.ModelViewSet):
    """
    UserViewSet:
    - list(): retorna todos os usuários ativos (is_active=True) ordenados por id.
      (inclui is_staff — necessário para os testes que criam admin + regular)
    - retrieve/update/destroy: retorna todos os usuários ordenados por id (para lookup funcionar).
    """
    swagger_tags = ["Usuários"]
    serializer_class = UserSerializer
    authentication_classes = [BasicAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    # Desabilita paginação para que response.data seja uma lista (os testes usam len(response.data))
    pagination_class = None

    def get_queryset(self):
        try:
            action = self.action
        except Exception:
            action = None

        if action == "list":
            # incluir is_staff — os testes criam admin (is_staff=True) e regular (is_staff=False)
            return User.objects.filter(is_active=True).order_by("id")
        return User.objects.all().order_by("id")

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Lista todos os usuários ativos")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Cria um novo usuário (Registro)")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Detalha um usuário específico (por ID)")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Atualiza completamente um usuário (PUT)")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Atualiza parcialmente um usuário (PATCH)")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Exclui logicamente um usuário (seta is_active=False)")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class GroupViewSet(viewsets.ModelViewSet):
    """
    GroupViewSet:
    - list(): retorna todos os grupos ordenados por id (o teste cria um grupo simples e espera vê-lo).
    - retrieve/update/destroy: retorna todos os grupos ordenados por id.
    """
    swagger_tags = ["Grupos"]
    serializer_class = GroupSerializer
    authentication_classes = [BasicAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    pagination_class = None

    def get_queryset(self):
        try:
            action = self.action
        except Exception:
            action = None

        if action == "list":
            # retornar todos os grupos — o teste cria um grupo Developers sem membros e espera encontrá-lo
            return Group.objects.all().order_by("id").distinct()
        return Group.objects.all().order_by("id")

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Lista todos os grupos de permissão")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Cria um novo grupo de permissão")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Detalha um grupo específico (por ID)")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Atualiza completamente um grupo (PUT)")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Atualiza parcialmente um grupo (PATCH)")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Exclui um grupo de permissão")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


# =====================================================================
# /avatar/<id>/ (Usado pelo Admin)
# =====================================================================
class UsersAvatarView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_summary="Obter avatar de um usuário específico (por ID)", # <--- ADICIONADO
        responses={"200": "Avatar (PNG ou imagem padrão)", "204": "Sem imagem (incluindo o padrão)"},
    )
    def get(self, request, user_id: int):
        user = get_object_or_404(User, pk=user_id)

        avatar_obj = getattr(user, "avatar", None)
        if not avatar_obj or not avatar_obj.avatar_bytes:
            return _default_avatar_response()

        try:
            b = bytes(avatar_obj.avatar_bytes)
        except Exception:
            return _default_avatar_response()

        resp = HttpResponse(b, content_type="image/png")
        resp["Content-Length"] = str(len(b))
        resp["Content-Disposition"] = f'inline; filename="{avatar_obj.avatar_name or "avatar.png"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        resp["ETag"] = _etag_for_bytes(b)
        return resp


# =====================================================================
# /avatar/me/ (Usado pela API/Jazzmin)
# =====================================================================
class UsersAvatarMeView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_summary="Obter o próprio avatar do usuário autenticado", # <--- ADICIONADO
        responses={"200": "Avatar (PNG ou imagem padrão)", "204": "Sem imagem (incluindo o padrão)"},
    )
    def get(self, request):
        avatar_obj = getattr(request.user, "avatar", None)
        if not avatar_obj or not avatar_obj.avatar_bytes:
            return _default_avatar_response()

        try:
            b = bytes(avatar_obj.avatar_bytes)
        except Exception:
            return _default_avatar_response()

        resp = HttpResponse(b, content_type="image/png")
        resp["Content-Length"] = str(len(b))
        resp["Content-Disposition"] = f'inline; filename="{avatar_obj.avatar_name or "avatar.png"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        resp["ETag"] = _etag_for_bytes(b)
        return resp


# =====================================================================
# /me/
# =====================================================================
class UsersMeView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"], 
        operation_summary="Obter dados do usuário autenticado (/me)", # <--- ADICIONADO
        responses={200: UserSerializer}
    )
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)