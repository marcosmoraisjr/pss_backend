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

from .models import Avatar
from .serializers import UserSerializer, GroupSerializer

from app_auth.auth import DefaultAuthMixin

User = get_user_model()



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

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Cria um novo usuário")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Recupera um usuário por ID")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Substitui um usuário por ID")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Atualiza parcialmente um usuário")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Usuários"], operation_summary="Remove um usuário por ID")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class GroupViewSet(DefaultAuthMixin, viewsets.ModelViewSet):
    """
    ViewSet para grupos.
    """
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



class UsersMeView(DefaultAuthMixin, APIView):
    permission_classes = [permissions.IsAuthenticated]
