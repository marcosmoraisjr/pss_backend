# app_orders/views.py
from typing import Optional

from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from app_orders.models.order_payments_models import Payment
from app_orders.services.order_payments_services import create_payment_attempt

from .models.order_models import Order
from .serializers import (
    OrderSerializer,
    OrderCreateUpdateSerializer,
)
from .services.order_services import (
    list_orders,
    get_order_by_id,
    update_order,  # agora fica so no order_services
    create_order,
)
from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError


class OrderViewSet(viewsets.ViewSet):
    @swagger_auto_schema(
        operation_id="listOrders",
        operation_summary="Listar pedidos",
        operation_description=(
            "Retorna a lista de pedidos do usuario autenticado.\n\n"
            "Filtro opcional por `status`: pending, paid, canceled, expired, failed."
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
                description="Parametros invalidos (ex.: status invalido).",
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
            "Retorna os dados completos de um pedido pelo ID.\n\n"
            "Somente retorna pedidos do usuario autenticado."
        ),
        tags=["Pedidos"],
        responses={
            200: openapi.Response(
                description="Pedido encontrado.",
                schema=OrderSerializer,
            ),
            404: openapi.Response(
                description="Pedido nao encontrado.",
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
            "Cria um novo pedido para o usuario autenticado e a primeira tentativa de pagamento.\n\n"
            "Campos obrigatorios:\n"
            "- `raffle` (ID da rifa)\n"
            "- `tickets_quantity` (quantidade de bilhetes)\n"
            "- `payment_method` (`pix` ou `credit_card`)\n"
            "- `payment_gateway` (ex.: `pagarme`)\n"
            "- `seller_code` (opcional, codigo/link do vendedor)\n"
            "- Se `payment_method = credit_card`: `card_token` e `installments`\n\n"
            "Total, comissao do vendedor, status e expiracao sao calculados automaticamente.\n"
            "Os bilhetes sao reservados e retornados em `ticket_numbers`; a primeira tentativa de pagamento aparece em `payments`."
        ),
        tags=["Pedidos"],
        request_body=OrderCreateUpdateSerializer,
        responses={
            201: openapi.Response(
                description="Pedido criado com sucesso.",
                schema=OrderSerializer,
            ),
            400: openapi.Response(
                description="Erro de validacao do serializer ou regra de negocio.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa nao encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def create(self, request: Request) -> Response:
        serializer = OrderCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = create_order(user=request.user,**serializer.validated_data)
            payment = create_payment_attempt(user=request.user,**serializer.validated_data)

        except HttpError as exc:
            raise exc

        out = OrderSerializer(order)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="updateOrder",
        operation_summary="Atualizar pedido",
        operation_description=(
            "Atualiza parcialmente um pedido.\n\n"
            "Somente os campos enviados serao modificados. "
            "Campos imutaveis: `id`, `user`, `raffle`, `order_code`, `created_at`.\n\n"
            "Atencao: dados de pagamento sao gerenciados pelas tentativas em `payments`."
        ),
        tags=["Pedidos"],
        request_body=OrderCreateUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Pedido atualizado com sucesso.",
                schema=OrderSerializer,
            ),
            400: openapi.Response(
                description="Erro de validacao do serializer ou regra de negocio.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Pedido nao encontrado.",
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
