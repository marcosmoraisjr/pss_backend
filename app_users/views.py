# app_users/views.py
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import viewsets, permissions, filters
from rest_framework.decorators import action
from rest_framework.response import Response

from .serializers import UserSerializer, GroupSerializer

User = get_user_model()

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Permissão personalizada: apenas admins podem criar/editar/deletar,
    usuários autenticados conseguem visualizar (GET).
    """
    def has_permission(self, request, view):
        # métodos "seguros" (GET, HEAD, OPTIONS) permitidos para qualquer autenticado
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        # operações mutáveis só para is_staff (ou is_superuser)
        return request.user and request.user.is_authenticated and request.user.is_staff


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet completo para o model User.
    Usa o UserSerializer criado acima.
    """
    queryset = User.objects.all().order_by("id")
    serializer_class = UserSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["username", "email", "first_name", "last_name"]
    ordering_fields = ["id", "username", "date_joined"]
    ordering = ["id"]

    # Exemplo de endpoint extra: /users/{pk}/set_password/
    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAdminUser])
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
    permission_classes = [permissions.IsAdminUser]  # apenas admins gerenciam grupos
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["id", "name"]
    ordering = ["id"]
