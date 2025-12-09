import hashlib
import os
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.shortcuts import get_object_or_404, redirect
from django.http import HttpResponse

from rest_framework import permissions, viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response

from drf_yasg.utils import swagger_auto_schema # Import Essencial

from .models import Avatar
from .serializers import UserSerializer, GroupSerializer

from app_auth.auth import DefaultAuthMixin

User = get_user_model()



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
        try:
            action = self.action
        except Exception:
            action = None

        if action == "list":
            return User.objects.filter(is_active=True).order_by("id")
        return User.objects.all().order_by("id")

class UsersAvatarView(APIView):
    permission_classes = [permissions.AllowAny]  

    def get(self, request, user_id, *args, **kwargs):
        user = get_object_or_404(User, pk=user_id)
        avatar_obj = getattr(user, "avatar", None)

        avatar_path = None
        if avatar_obj is not None:
            avatar_path = avatar_obj.avatar

        # Se não tem avatar cadastrado, manda para um default
        if not avatar_path:
            default_url = settings.STATIC_URL.rstrip("/") + "/img/avatar_default.png"
            return redirect(default_url)

        # Se já for uma URL absoluta (CDN, S3, etc), redireciona direto
        if avatar_path.startswith("http://") or avatar_path.startswith("https://"):
            return redirect(avatar_path)

        # Se for path relativo, monta com MEDIA_URL
        if avatar_path.startswith("/"):
            url = avatar_path
        else:
            url = settings.MEDIA_URL.rstrip("/") + "/" + avatar_path.lstrip("/")

        return redirect(url)

class UsersAvatarMeView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return UsersAvatarView().get(request, user_id=request.user.id)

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
