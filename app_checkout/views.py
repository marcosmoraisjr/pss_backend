from typing import Optional

from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .serializers import (
    CheckoutCreateSerializer,
    CheckoutResponseSerializer,
)
from .services import (
    get_checkout_by_id,
    create_checkout,
)
from app_core.errors.serializer import ErrorResponseSerializer


class CheckoutViewSet(viewsets.ViewSet):
    def get_permissions(self):
        """
        Permite consultar checkout sem autenticação (para visualizar status).
        Criar requer autenticação.
        """
        if self.action == "retrieve":
            return [AllowAny()]
        return [IsAuthenticated()]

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
