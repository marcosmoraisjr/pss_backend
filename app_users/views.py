# app_users/views.py
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import viewsets, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import FileResponse, HttpResponseRedirect, Http404
from django.shortcuts import get_object_or_404
from django.core.files.storage import default_storage
from drf_yasg.utils import swagger_auto_schema
import os

from .serializers import UserSerializer, GroupSerializer

User = get_user_model()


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


def user_avatar(request, user_id):
    """
    Rota pública que retorna (ou redireciona para) o avatar do usuário.
    """
    user = get_object_or_404(User, pk=user_id)

    candidate_fields = [
        "avatar", "avatar_url", "image", "photo", "picture",
        "profile_image", "profile_photo",
    ]

    for field in candidate_fields:
        if not hasattr(user, field):
            continue
        val = getattr(user, field)
        if not val:
            continue

        url = None
        if hasattr(val, "url"):
            try:
                url = val.url
            except Exception:
                pass
        elif isinstance(val, str):
            url = val.strip()

        if not url:
            continue

        if url.startswith("http://") or url.startswith("https://"):
            return HttpResponseRedirect(url)

        file_path = None
        try:
            if hasattr(val, "path"):
                file_path = val.path
            elif hasattr(default_storage, "path"):
                file_path = default_storage.path(url)
            else:
                from django.conf import settings
                file_path = os.path.join(getattr(settings, "MEDIA_ROOT", ""), url.lstrip("/"))
        except Exception:
            file_path = None

        if file_path and os.path.exists(file_path):
            return FileResponse(open(file_path, "rb"))

    return HttpResponseRedirect("/static/vendor/adminlte/img/user2-160x160.jpg")
