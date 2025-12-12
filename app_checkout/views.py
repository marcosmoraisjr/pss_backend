from typing import Optional

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Checkout
from .serializers import (
    CheckoutCreateSerializer,
    CheckoutResponseSerializer,
)
from .services import (
    list_checkouts,
    get_checkout_by_id,
    create_checkout,
    confirm_checkout,
    cancel_checkout,
)
from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError


class CheckoutViewSet(viewsets.ViewSet):
    def get_permissions(self):
        """
        Permite consultar checkout sem autenticação (para visualizar status).
        Criar e outras ações requerem autenticação.
        """
        if self.action == "retrieve":
            return [AllowAny()]
        return [IsAuthenticated()]

    @swagger_auto_schema(
        operation_id="listCheckouts",
        operation_summary="Listar checkouts",
        operation_description=(
            "Retorna uma lista de checkouts do usuário autenticado.\n\n"
            "Você pode filtrar pelo status usando o parâmetro de query `status`.\n"
            "Status válidos: `pending`, `completed`, `expired`, `canceled`."
        ),
        tags=["Checkout"],
        manual_parameters=[
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description="Filtra os checkouts pelo status.",
                enum=[choice[0] for choice in Checkout.Status.choices],
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de checkouts retornada com sucesso.",
                schema=CheckoutResponseSerializer(many=True),
            ),
            400: openapi.Response(
                description="Parâmetros inválidos (ex.: status inválido).",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def list(self, request: Request) -> Response:
        status_param: Optional[str] = request.query_params.get("status")
        checkouts = list_checkouts(user=request.user, status=status_param)
        serializer = CheckoutResponseSerializer(checkouts, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="getCheckout",
        operation_summary="Obter checkout por ID",
        operation_description=(
            "Retorna os dados completos de um checkout a partir do seu ID.\n\n"
            "Este endpoint não requer autenticação para permitir checkout anônimo."
        ),
        tags=["Checkout"],
        responses={
            200: openapi.Response(
                description="Checkout encontrado.",
                schema=CheckoutResponseSerializer,
            ),
            404: openapi.Response(
                description="Checkout não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def retrieve(self, request: Request, pk: Optional[str] = None) -> Response:
        # Não filtra por user para permitir checkout anônimo
        checkout = get_checkout_by_id(pk)
        serializer = CheckoutResponseSerializer(checkout)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="createCheckout",
        operation_summary="Criar novo checkout",
        operation_description=(
            "Cria um novo checkout (reserva temporária de bilhetes).\n\n"
            "**Requer autenticação.**\n\n"
            "Campos obrigatórios:\n"
            "- `raffle` (ID da rifa)\n"
            "- `tickets_quantity` (quantidade de bilhetes a reservar)\n\n"
            "O checkout expira após 15 minutos. Use o campo `seconds_remaining` "
            "para exibir um timer no frontend.\n\n"
            "Os bilhetes reservados são retornados em `ticket_numbers`."
        ),
        tags=["Checkout"],
        request_body=CheckoutCreateSerializer,
        responses={
            201: openapi.Response(
                description="Checkout criado com sucesso.",
                schema=CheckoutResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação ou não há bilhetes suficientes.",
                schema=ErrorResponseSerializer,
            ),
            401: openapi.Response(
                description="Não autenticado.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def create(self, request: Request) -> Response:
        serializer = CheckoutCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        checkout = create_checkout(
            user=request.user,
            **serializer.validated_data,
        )

        out = CheckoutResponseSerializer(checkout)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="confirmCheckout",
        operation_summary="Confirmar checkout",
        operation_description=(
            "Confirma o checkout, criando o Order e marcando os bilhetes como comprados.\n\n"
            "Este endpoint deve ser chamado após o pagamento ser confirmado.\n\n"
            "Retorna o checkout atualizado com o `order` preenchido."
        ),
        tags=["Checkout"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "seller_commission_percent": openapi.Schema(
                    type=openapi.TYPE_NUMBER,
                    description="Percentual de comissão do vendedor (opcional).",
                ),
                "seller_commission_amount": openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    description="Valor da comissão do vendedor em centavos (opcional).",
                ),
            },
        ),
        responses={
            200: openapi.Response(
                description="Checkout confirmado com sucesso.",
                schema=CheckoutResponseSerializer,
            ),
            400: openapi.Response(
                description="Checkout não está pendente ou expirou.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Checkout não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="confirm")
    def confirm(self, request: Request, pk: Optional[str] = None) -> Response:
        checkout = get_checkout_by_id(pk, user=request.user)

        checkout = confirm_checkout(
            checkout,
            seller_commission_percent=request.data.get("seller_commission_percent"),
            seller_commission_amount=request.data.get("seller_commission_amount", 0),
        )

        out = CheckoutResponseSerializer(checkout)
        return Response(out.data)

    @swagger_auto_schema(
        operation_id="cancelCheckout",
        operation_summary="Cancelar checkout",
        operation_description=(
            "Cancela um checkout pendente e libera os bilhetes reservados.\n\n"
            "Somente checkouts com status `pending` podem ser cancelados."
        ),
        tags=["Checkout"],
        responses={
            200: openapi.Response(
                description="Checkout cancelado com sucesso.",
                schema=CheckoutResponseSerializer,
            ),
            400: openapi.Response(
                description="Checkout não está pendente.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Checkout não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request: Request, pk: Optional[str] = None) -> Response:
        checkout = get_checkout_by_id(pk, user=request.user)

        try:
            checkout = cancel_checkout(checkout)
        except HttpError as exc:
            raise exc

        out = CheckoutResponseSerializer(checkout)
        return Response(out.data)
