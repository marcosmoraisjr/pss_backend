# app_users/views.py
"""
Views do app_users — versão definitiva sem BasicAuthentication.
- Usa DefaultAuthMixin (que por sua vez usa CompositeAuthentication).
- Mantém toda a lógica de avatar, ETag, Content-Disposition e cache.
- Corrige o queryset do GroupViewSet para retornar Group.objects.
- CORREÇÃO SWAGGER: O GroupViewSet agora tem todos os seus métodos decorados com
  @swagger_auto_schema(tags=["Grupos"]) para forçar o agrupamento em português.
"""
import hashlib
import os
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404
from django.http import HttpResponse

from rest_framework import permissions, viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response

from drf_yasg.utils import swagger_auto_schema # Import Essencial

from .models import UserProfile, Address
from .serializers import UserSerializer, GroupSerializer, AddressSerializer

# Import do mixin de autenticação composto (CompositeAuthentication via DefaultAuthMixin)
from app_auth.auth import DefaultAuthMixin

User = get_user_model()


# ---------------------------------------------------------------------
# Helpers de avatar / default avatar (SEM ALTERAÇÃO)
# ---------------------------------------------------------------------
def _default_avatar_path():
    """
    Retorna o caminho absoluto do avatar padrão dentro de /static/img/.
    Garanta que o arquivo exista: static/img/avatar_default.png
    """
    base = getattr(settings, "BASE_DIR", None) or os.getcwd()
    return os.path.join(base, "static", "img", "avatar_default.png")


def _default_avatar_response():
    """
    Retorna HttpResponse com o conteúdo do avatar padrão (image/png)
    ou 204 caso não exista a imagem padrão.
    Mantém headers úteis: Content-Length, Content-Disposition, Cache-Control, ETag.
    """
    path = _default_avatar_path()
    if not os.path.exists(path):
        return HttpResponse(status=204)

    with open(path, "rb") as f:
        data = f.read()

    resp = HttpResponse(data, content_type="image/png")
    resp["Content-Length"] = str(len(data))
    resp["Content-Disposition"] = 'inline; filename="avatar_default.png"'
    resp["Cache-Control"] = "max-age=3600, public"
    resp["ETag"] = hashlib.md5(data).hexdigest()
    return resp


def _etag_for_bytes(b: bytes) -> str:
    """Gera ETag (md5) para um blob de bytes. Em erro, retorna token default."""
    try:
        return hashlib.md5(b).hexdigest()
    except Exception:
        return "no-etag"


# ---------------------------------------------------------------------
# UserViewSet / GroupViewSet
# ---------------------------------------------------------------------
class UserViewSet(DefaultAuthMixin, viewsets.ModelViewSet):
    """
    ViewSet para usuários.
    - Usa DefaultAuthMixin para garantir Session (sem CSRF falso) + JWT.
    - permission_classes: IsAuthenticated
    """
    # MANTIDO: O decorator é aplicado em cada método abaixo.
    # Removida a propriedade 'swagger_tags' da classe, pois o decorator a substitui.
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        try:
            action = self.action
        except Exception:
            action = None

        # list() retorna apenas usuários ativos (is_active=True)
        if action == "list":
            return User.objects.filter(is_active=True).order_by("id")
        # demais ações usam queryset completo (para lookup funcionar em admin/testes)
        return User.objects.all().order_by("id")

    # Decorators para o Swagger — (MANTIDOS como estavam)
    @swagger_auto_schema(tags=["Usuários"], operation_summary="Lista todos os usuários ativos")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Cria um novo usuário (POST /users/)")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Recupera um usuário por ID (GET /users/{id}/)")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Substitui um usuário por ID (PUT /users/{id}/)")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Atualiza parcialmente um usuário (PATCH /users/{id}/)")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Remove um usuário por ID (DELETE /users/{id}/)")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class GroupViewSet(DefaultAuthMixin, viewsets.ModelViewSet):
    """
    ViewSet para grupos.
    """
    # 🚨 CORREÇÃO: Removendo a propriedade 'swagger_tags' da classe
    # Não usar: swagger_tags = ["Grupos"] 
    serializer_class = GroupSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        # Retorna objetos Group corretamente ordenados
        return Group.objects.all().order_by("id")

    # 🚨 CORREÇÃO PRINCIPAL: Decorar TODOS os métodos CRUD para forçar a tag "Grupos"

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Lista todos os grupos (GET /groups/)")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Cria um novo grupo (POST /groups/)")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Recupera um grupo por ID (GET /groups/{id}/)")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Substitui um grupo por ID (PUT /groups/{id}/)")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Atualiza parcialmente um grupo (PATCH /groups/{id}/)")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Grupos"], operation_summary="Remove um grupo por ID (DELETE /groups/{id}/)")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


# ---------------------------------------------------------------------
# Avatar endpoints (binário) — usados pelo admin/jazzmin e pela API (SEM ALTERAÇÃO)
# ---------------------------------------------------------------------
class UsersAvatarView(DefaultAuthMixin, APIView):
    """
    GET /avatar/<user_id>/  -> retorna o binário do avatar do usuário identificado.
    - Se o usuário não tem avatar, retorna avatar padrão.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Obter avatar de um usuário por ID (GET /avatar/{user_id}/)")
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


class UsersAvatarMeView(DefaultAuthMixin, APIView):
    """
    GET /avatar/me/ -> retorna o avatar do usuário autenticado (binário).
    Usado pelo Jazzmin/JS do admin para exibir avatar no painel.
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Obter avatar do usuário autenticado (GET /avatar/me/)")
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


# ---------------------------------------------------------------------
# Address endpoint (usuário autenticado)
# ---------------------------------------------------------------------
class AddressMeView(DefaultAuthMixin, APIView):
    """
    GET /address/me/    -> retorna o endereço do usuário autenticado (ou null)
    PUT /address/me/    -> cria ou substitui o endereço do usuário autenticado
    PATCH /address/me/  -> atualiza parcialmente o endereço
    DELETE /address/me/ -> remove o endereço do usuário autenticado
    """
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Endereço"],
        operation_summary="Obter endereço do usuário autenticado",
        responses={200: AddressSerializer}
    )
    def get(self, request):
        try:
            address = request.user.address
            return Response(AddressSerializer(address).data)
        except Address.DoesNotExist:
            return Response(None)

    @swagger_auto_schema(
        tags=["Endereço"],
        operation_summary="Criar ou substituir endereço do usuário autenticado",
        request_body=AddressSerializer,
        responses={200: AddressSerializer}
    )
    def put(self, request):
        try:
            address = request.user.address
            serializer = AddressSerializer(address, data=request.data)
        except Address.DoesNotExist:
            serializer = AddressSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data)

    @swagger_auto_schema(
        tags=["Endereço"],
        operation_summary="Atualizar parcialmente endereço do usuário autenticado",
        request_body=AddressSerializer,
        responses={200: AddressSerializer}
    )
    def patch(self, request):
        try:
            address = request.user.address
        except Address.DoesNotExist:
            return Response(
                {"detail": "Endereço não encontrado. Use PUT para criar."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = AddressSerializer(address, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @swagger_auto_schema(
        tags=["Endereço"],
        operation_summary="Remover endereço do usuário autenticado",
        responses={204: "No Content"}
    )
    def delete(self, request):
        try:
            address = request.user.address
            address.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Address.DoesNotExist:
            return Response(status=status.HTTP_204_NO_CONTENT)
