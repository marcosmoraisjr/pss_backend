from typing import Optional
from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.decorators import action  
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import Raffle
from .serializers import (
    RaffleImageCreateSerializer,
    RaffleSerializer,
    RaffleCreateUpdateSerializer,
    RaffleImageSerializer,
)
from .services import (
    list_raffles,
    get_raffle_by_id,
    create_raffle,
    update_raffle,
    delete_raffle,
    list_raffle_images,
    add_image_to_raffle,
    get_raffle_image_by_id,
    delete_raffle_image,
)

from app_core.errors.serializer import ErrorResponseSerializer

class RaffleViewSet(viewsets.ViewSet):
    @swagger_auto_schema(
        operation_id="listRaffles",
        operation_summary="Listar rifas",
        operation_description=(
            "Retorna uma lista de rifas.\n\n"
            "Você pode filtrar pelo status usando o parâmetro de query `status`.\n"
            "Status válidos: `draft`, `active`, `finished`, `canceled`."
        ),
        tags=["Rifas"],
        manual_parameters=[
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description="Filtra as rifas pelo status.",
                enum=[choice[0] for choice in Raffle.Status.choices],
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de rifas retornada com sucesso.",
                schema=RaffleSerializer(many=True),
            ),
            400: openapi.Response(
                description="Parâmetros inválidos (ex.: status inválido).",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def list(self, request: Request) -> Response:
        status_param: Optional[str] = request.query_params.get("status")
        raffles = list_raffles(status=status_param)
        serializer = RaffleSerializer(raffles, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="getRaffle",
        operation_summary="Obter rifa por ID",
        operation_description="Retorna os dados completos de uma rifa a partir do seu ID.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Rifa encontrada.",
                schema=RaffleSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def retrieve(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        serializer = RaffleSerializer(raffle)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="createRaffle",
        operation_summary="Criar nova rifa",
        operation_description=(
            "Cria uma nova rifa.\n\n"
            "Campos obrigatórios:\n"
            "- `title`\n"
            "- `description`\n"
            "- `ticket_price` (centavos)\n"
            "- `max_tickets`\n"
            "- `max_tickets_per_user`\n"
            "- `status` (`draft`, `active`, `finished`, `canceled`)\n"
        ),
        tags=["Rifas"],
        request_body=RaffleCreateUpdateSerializer,
        responses={
            201: openapi.Response(
                description="Rifa criada com sucesso.",
                schema=RaffleSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação do serializer (campos obrigatórios, tipos, etc.).",
                schema=ErrorResponseSerializer,
            ),
            422: openapi.Response(
                description="Regra de negócio violada (ex.: max_tickets_per_user > max_tickets).",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def create(self, request: Request) -> Response:
        serializer = RaffleCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raffle = create_raffle(**serializer.validated_data)
        out = RaffleSerializer(raffle)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="updateRaffle",
        operation_summary="Atualizar rifa",
        operation_description=(
            "Atualiza parcialmente uma rifa.\n\n"
            "Somente os campos enviados no corpo serão modificados."
        ),
        tags=["Rifas"],
        request_body=RaffleCreateUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Rifa atualizada com sucesso.",
                schema=RaffleSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação do serializer.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
            422: openapi.Response(
                description="Regra de negócio violada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def partial_update(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        serializer = RaffleCreateUpdateSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        raffle = update_raffle(raffle, **serializer.validated_data)
        out = RaffleSerializer(raffle)
        return Response(out.data)

    @swagger_auto_schema(
        operation_id="deleteRaffle",
        operation_summary="Excluir rifa",
        operation_description="Exclui definitivamente uma rifa.",
        tags=["Rifas"],
        responses={
            204: openapi.Response(
                description="Rifa excluída com sucesso (sem corpo).",
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
            500: openapi.Response(
                description="Erro interno ao tentar excluir a rifa.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def destroy(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        delete_raffle(raffle)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @swagger_auto_schema(
        operation_id="listRaffleImages",
        operation_summary="Listar imagens de uma rifa",
        operation_description="Retorna todas as imagens associadas a uma rifa.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Lista de imagens retornada com sucesso.",
                schema=RaffleImageSerializer(many=True),
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["get"], url_path="images")
    def list_images(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        images = list_raffle_images(raffle=raffle)
        serializer = RaffleImageSerializer(images, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="addRaffleImage",
        operation_summary="Adicionar imagem a uma rifa",
        operation_description=(
            "Adiciona uma nova imagem à rifa.\n\n"
            "Limite de **3 imagens por rifa**.\n"
            "Envie o payload como `multipart/form-data` com o campo `image`."
        ),
        tags=["Rifas"],
        request_body=RaffleImageCreateSerializer,
        responses={
            201: openapi.Response(
                description="Imagem adicionada com sucesso.",
                schema=RaffleImageSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação ou limite de imagens excedido.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @list_images.mapping.post
    def add_image(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        serializer = RaffleImageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raffle_image = add_image_to_raffle(
            raffle=raffle,
            **serializer.validated_data,
        )
        out = RaffleImageSerializer(raffle_image)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="deleteRaffleImage",
        operation_summary="Excluir imagem de uma rifa",
        operation_description="Exclui uma imagem específica de uma rifa.",
        tags=["Rifas"],
        responses={
            204: openapi.Response(
                description="Imagem excluída com sucesso.",
            ),
            404: openapi.Response(
                description="Rifa ou imagem não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(
        detail=True,
        methods=["delete"],
        url_path=r"images/(?P<image_id>[0-9a-f-]{36})",
    )
    def delete_image(self, request: Request, pk: Optional[str] = None, image_id: str = "") -> Response:
        raffle = get_raffle_by_id(pk)
        raffle_image = get_raffle_image_by_id(raffle=raffle, image_id=image_id)
        delete_raffle_image(raffle_image)
        return Response(status=status.HTTP_204_NO_CONTENT)
