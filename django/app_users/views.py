# app_users/views.py
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from rest_framework import permissions, status, viewsets
from rest_framework.authentication import BasicAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_yasg.utils import swagger_auto_schema

from .serializers import GroupSerializer, UserSerializer


User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """
    CRUD de usuários.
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

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="getUsers",
        operation_summary="Listar usuários",
        operation_description="Retorna usuários ativos ordenados por criação.",
        responses={200: UserSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="createUser",
        operation_summary="Criar usuário",
        responses={201: UserSerializer()},
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="getUser",
        operation_summary="Buscar usuário por ID",
        responses={200: UserSerializer()},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="updateUser",
        operation_summary="Atualizar usuário (PUT)",
        responses={200: UserSerializer()},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="patchUser",
        operation_summary="Atualizar usuário (PATCH)",
        responses={200: UserSerializer()},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="deleteUser",
        operation_summary="Remover usuário",
        responses={204: "Usuário removido"},
    )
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

    @swagger_auto_schema(
        tags=["Grupos"],
        operation_id="getGroups",
        operation_summary="Listar grupos",
        responses={200: GroupSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Grupos"],
        operation_id="createGroup",
        operation_summary="Criar grupo",
        responses={201: GroupSerializer()},
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Grupos"],
        operation_id="getGroup",
        operation_summary="Buscar grupo por ID",
        responses={200: GroupSerializer()},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Grupos"],
        operation_id="updateGroup",
        operation_summary="Atualizar grupo (PUT)",
        responses={200: GroupSerializer()},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Grupos"],
        operation_id="patchGroup",
        operation_summary="Atualizar grupo (PATCH)",
        responses={200: GroupSerializer()},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Grupos"],
        operation_id="deleteGroup",
        operation_summary="Remover grupo",
        responses={204: "Grupo removido"},
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
class UsersMeView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [permissions.IsAuthenticated]

    @swagger_auto_schema(
        tags=["Usuários"],
        operation_id="getUserMe",
        operation_summary="Buscar usuário autenticado",
        operation_description="Retorna os dados do usuário autenticado pelo token atual.",
        responses={200: UserSerializer()},
    )
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
