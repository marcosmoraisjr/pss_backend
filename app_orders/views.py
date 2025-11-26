from typing import Optional

from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Order
from .serializers import (
    OrderSerializer,
    OrderCreateUpdateSerializer,
)
from .services.order_services import (
    list_orders,
    get_order_by_id,
    create_order,
    update_order,
)
from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError


class OrderViewSet(viewsets.ViewSet):
    @swagger_auto_schema(
        operation_id="listOrders",
        operation_summary="Listar pedidos",
        operation_description=(
            "Retorna uma lista de pedidos do usuário autenticado.\n\n"
            "Você pode filtrar pelo status usando o parâmetro de query `status`.\n"
            "Status válidos: `pending`, `paid`, `canceled`, `expired`, `failed`."
        ),
        tags=["Pedidos"],
        manual_parameters=[
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description="Filtra os pedidos pelo status.",
                enum=[choice[0] for choice in Order.Status.choices],
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de pedidos retornada com sucesso.",
                schema=OrderSerializer(many=True),
            ),
            400: openapi.Response(
                description="Parâmetros inválidos (ex.: status inválido).",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def list(self, request: Request) -> Response:
        status_param: Optional[str] = request.query_params.get("status")
        orders = list_orders(user=request.user, status=status_param)
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="getOrder",
        operation_summary="Obter pedido por ID",
        operation_description=(
            "Retorna os dados completos de um pedido a partir do seu ID.\n\n"
            "Somente retorna pedidos pertencentes ao usuário autenticado."
        ),
        tags=["Pedidos"],
        responses={
            200: openapi.Response(
                description="Pedido encontrado.",
                schema=OrderSerializer,
            ),
            404: openapi.Response(
                description="Pedido não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def retrieve(self, request: Request, pk: Optional[str] = None) -> Response:
        order = get_order_by_id(pk, user=request.user)
        serializer = OrderSerializer(order)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="createOrder",
        operation_summary="Criar novo pedido",
        operation_description=(
            "Cria um novo pedido para o usuário autenticado.\n\n"
            "Campos obrigatórios mínimos:\n"
            "- `raffle` (ID da rifa)\n"
            "- `tickets_quantity` (quantidade de bilhetes que serão reservados)\n"
            "- `payment_method` (`pix`, `credit_card`, `boleto`, ...)\n"
            "- `payment_gateway` (ex.: `stripe`, `pagarme`)\n"
            "- `total_amount` (centavos)\n\n"
            "Campos opcionais incluem informações de cartão, Pix, comissões, etc.\n\n"
            "Os bilhetes são escolhidos de forma segura e retornados em `ticket_numbers`."
        ),
        tags=["Pedidos"],
        request_body=OrderCreateUpdateSerializer,
        responses={
            201: openapi.Response(
                description="Pedido criado com sucesso.",
                schema=OrderSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação do serializer ou regra de negócio.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def create(self, request: Request) -> Response:
        serializer = OrderCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = create_order(
                user=request.user,
                **serializer.validated_data,
            )
        except HttpError as exc:
            raise exc

        out = OrderSerializer(order)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="updateOrder",
        operation_summary="Atualizar pedido",
        operation_description=(
            "Atualiza parcialmente um pedido.\n\n"
            "Somente os campos enviados no corpo serão modificados. "
            "Campos imutáveis: `id`, `user`, `raffle`, `order_code`, `created_at`."
        ),
        tags=["Pedidos"],
        request_body=OrderCreateUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Pedido atualizado com sucesso.",
                schema=OrderSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação do serializer ou regra de negócio.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Pedido não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def partial_update(self, request: Request, pk: Optional[str] = None) -> Response:
        order = get_order_by_id(pk, user=request.user)

        serializer = OrderCreateUpdateSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        try:
            order = update_order(order, **serializer.validated_data)
        except HttpError as exc:
            raise exc

        out = OrderSerializer(order)
        return Response(out.data)
