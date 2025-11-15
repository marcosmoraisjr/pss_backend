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
    🚨 CORREÇÃO: O caminho foi alterado para 'static/img/avatar_default.png'
    """
    base = getattr(settings, "BASE_DIR", None) or os.getcwd()
    # 🚨 CORREÇÃO: Novo caminho
    return os.path.join(base, "static", "img", "avatar_default.png")


def _default_avatar_response():
    """
    Sempre retorna avatar_default.png ou 204 No Content (se não encontrar a imagem padrão).
    """
    path = _default_avatar_path()
    
    # 🚨 Se a imagem padrão não existe, retorna 204 No Content (o cliente deve tratar este status)
    if not os.path.exists(path):
        return HttpResponse(status=204) # 204 No Content

    with open(path, "rb") as f:
        data = f.read()

    # O nome do arquivo foi alterado para refletir o caminho correto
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
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]


class GroupViewSet(viewsets.ModelViewSet):
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated]


# =====================================================================
# /avatar/<id>/ (Usado pelo Admin)
# =====================================================================
class UsersAvatarView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"],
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
        tags=["Usuários"],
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
        tags=["Usuários"],
        responses={200: UserSerializer}
    )
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)