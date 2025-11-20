# app_users/views.py
import hashlib
import os
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404

from rest_framework import permissions, viewsets, status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema # 🚨 Importar

from .models import Avatar
from .serializers import UserSerializer, GroupSerializer


User = get_user_model()


# =====================================================================
# CAMINHO DO AVATAR PADRÃO — USAR SEMPRE ESTE
# =====================================================================
def _default_avatar_path():
    """
    Retorna o path absoluto do avatar padrão.
    🚨 Certifique-se de que o caminho 'static/img/avatar_default.png' está correto
    """
    base = getattr(settings, "BASE_DIR", None) or os.getcwd()
    # 🚨 Novo caminho (ajuste conforme seu projeto)
    return os.path.join(base, "static", "img", "avatar_default.png")


def _default_avatar_response():
    """
    Sempre retorna avatar_default.png ou 204 No Content (se não encontrar a imagem padrão).
    """
    path = _default_avatar_path()
    
    # 🚨 Se a imagem padrão não existe, retorna 204 No Content
    if not os.path.exists(path):
        return HttpResponse(status=204) # 204 No Content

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
    # 🎯 CORREÇÃO: Agrupamento em "Usuários"
    # Este atributo é frequentemente ignorado pelo DefaultRouter, mas mantido por consistência.
    # A correção real está nos métodos abaixo.
    swagger_tags = ['Usuários'] 
    
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    # 🚨 CORREÇÃO: Força a tag "Usuários" para todos os métodos do CRUD
    @swagger_auto_schema(tags=['Usuários'])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Usuários'])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Usuários'])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Usuários'])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Usuários'])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Usuários'])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
    # -------------------------------------------------------------------


class GroupViewSet(viewsets.ModelViewSet):
    # 🎯 CORREÇÃO: Agrupamento em "Grupos"
    swagger_tags = ['Grupos']
    
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated]

    # 🚨 CORREÇÃO: Força a tag "Grupos" para todos os métodos do CRUD
    # Se você também tinha um grupo "groups" e "Grupos" duplicado, esta é a correção.
    @swagger_auto_schema(tags=['Grupos'])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Grupos'])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Grupos'])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Grupos'])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Grupos'])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=['Grupos'])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
    # -------------------------------------------------------------------


# =====================================================================
# /avatar/<id>/ (Usado pelo Admin)
# =====================================================================
class UsersAvatarView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"], # <--- Mantido "Usuários"
        responses={"200": "Avatar (PNG ou imagem padrão)", "204": "Sem imagem (incluindo o padrão)"}
    )
    def get(self, request, user_id: int):
        user = get_object_or_404(User, pk=user_id)

        avatar_obj = getattr(user, "avatar", None)
        if not avatar_obj or not avatar_obj.avatar_bytes:
            # Não tem avatar no banco, retorna o padrão
            return _default_avatar_response()

        try:
            b = bytes(avatar_obj.avatar_bytes)
        except Exception:
            # Erro ao ler os bytes, retorna o padrão
            return _default_avatar_response()

        bio = BytesIO(b)
        resp = FileResponse(bio, content_type="image/png")
        resp["Content-Length"] = str(len(b))
        resp["Content-Disposition"] = f'inline; filename="{avatar_obj.avatar_name or "avatar.png"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        resp["ETag"] = _etag_for_bytes(b)
        return resp


# =====================================================================
# /avatar/me/ (Usado pela API/Jazzmin)
# =====================================================================
class UsersAvatarMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"], # <--- Mantido "Usuários"
        responses={"200": "Avatar (PNG ou imagem padrão)", "204": "Sem imagem (incluindo o padrão)"}
    )
    def get(self, request):
        avatar_obj = getattr(request.user, "avatar", None)
        if not avatar_obj or not avatar_obj.avatar_bytes:
            # Não tem avatar no banco, retorna o padrão
            return _default_avatar_response()

        try:
            b = bytes(avatar_obj.avatar_bytes)
        except Exception:
            # Erro ao ler os bytes, retorna o padrão
            return _default_avatar_response()

        bio = BytesIO(b)
        resp = FileResponse(bio, content_type="image/png")
        resp["Content-Length"] = str(len(b))
        resp["Content-Disposition"] = f'inline; filename="{avatar_obj.avatar_name or "avatar.png"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        resp["ETag"] = _etag_for_bytes(b)
        return resp


# =====================================================================
# /me/
# =====================================================================
class UsersMeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"], # <--- Mantido "Usuários"
        responses={200: UserSerializer}
    )
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)