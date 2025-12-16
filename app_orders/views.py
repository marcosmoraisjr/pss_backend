import logging
from typing import Optional

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Order, OrderPayment
from .serializers import (
    OrderCreateSerializer,
    OrderUpdateSerializer,
    OrderResponseSerializer,
    OrderPaymentCreateSerializer,
    OrderPaymentUpdateSerializer,
    OrderPaymentResponseSerializer,
)
from .services import (
    list_orders,
    get_order_by_id,
    create_order,
    update_order,
    cancel_order,
    list_order_payments,
    get_payment_by_id,
    create_pix_payment,
    update_payment,
    mark_payment_as_paid,
    mark_payment_as_failed,
    process_webhook,
)
from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError

logger = logging.getLogger(__name__)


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
                schema=OrderResponseSerializer(many=True),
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
        serializer = OrderResponseSerializer(orders, many=True)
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
                schema=OrderResponseSerializer,
            ),
            404: openapi.Response(
                description="Pedido não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def retrieve(self, request: Request, pk: Optional[str] = None) -> Response:
        order = get_order_by_id(pk, user=request.user)
        serializer = OrderResponseSerializer(order)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="createOrder",
        operation_summary="Criar novo pedido",
        operation_description=(
            "Cria um novo pedido (checkout) para o usuário autenticado.\n\n"
            "Campos obrigatórios:\n"
            "- `raffle` (ID da rifa)\n"
            "- `tickets_quantity` (quantidade de bilhetes a reservar)\n\n"
            "O valor total é calculado automaticamente (tickets_quantity × ticket_price).\n"
            "O pedido expira em 15 minutos se não for pago.\n"
            "Os bilhetes são reservados automaticamente e retornados em `ticket_numbers`.\n\n"
            "Após criar o pedido, crie um pagamento PIX usando POST /payments/."
        ),
        tags=["Pedidos"],
        request_body=OrderCreateSerializer,
        responses={
            201: openapi.Response(
                description="Pedido criado com sucesso.",
                schema=OrderResponseSerializer,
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
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = create_order(
                user=request.user,
                **serializer.validated_data,
            )
        except HttpError as exc:
            raise exc

        out = OrderResponseSerializer(order)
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
        request_body=OrderUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Pedido atualizado com sucesso.",
                schema=OrderResponseSerializer,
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

        serializer = OrderUpdateSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        try:
            order = update_order(order, **serializer.validated_data)
        except HttpError as exc:
            raise exc

        out = OrderResponseSerializer(order)
        return Response(out.data)

    @swagger_auto_schema(
        operation_id="cancelOrder",
        operation_summary="Cancelar pedido",
        operation_description=(
            "Cancela um pedido pendente e libera os bilhetes reservados.\n\n"
            "Somente pedidos com status `pending` podem ser cancelados."
        ),
        tags=["Pedidos"],
        responses={
            200: openapi.Response(
                description="Pedido cancelado com sucesso.",
                schema=OrderResponseSerializer,
            ),
            400: openapi.Response(
                description="Pedido não pode ser cancelado (status inválido).",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Pedido não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request: Request, pk: Optional[str] = None) -> Response:
        order = get_order_by_id(pk, user=request.user)

        try:
            order = cancel_order(order)
        except HttpError as exc:
            raise exc

        out = OrderResponseSerializer(order)
        return Response(out.data)


class OrderPaymentViewSet(viewsets.ViewSet):
    @swagger_auto_schema(
        operation_id="listPayments",
        operation_summary="Listar pagamentos",
        operation_description=(
            "Retorna uma lista de pagamentos.\n\n"
            "Você pode filtrar por pedido usando `order_id` e por status usando `status`.\n"
            "Status válidos: `pending`, `processing`, `paid`, `failed`, `refunded`, `canceled`."
        ),
        tags=["Pagamentos"],
        manual_parameters=[
            openapi.Parameter(
                name="order_id",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description="Filtra os pagamentos pelo ID do pedido.",
            ),
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description="Filtra os pagamentos pelo status.",
                enum=[choice[0] for choice in OrderPayment.Status.choices],
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de pagamentos retornada com sucesso.",
                schema=OrderPaymentResponseSerializer(many=True),
            ),
            400: openapi.Response(
                description="Parâmetros inválidos.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def list(self, request: Request) -> Response:
        order_id: Optional[str] = request.query_params.get("order_id")
        status_param: Optional[str] = request.query_params.get("status")

        order = None
        if order_id:
            order = get_order_by_id(order_id, user=request.user)

        payments = list_order_payments(order=order, status=status_param)

        # Filtra por usuário se não foi filtrado por order
        if order is None:
            payments = payments.filter(order__user=request.user)

        serializer = OrderPaymentResponseSerializer(payments, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="getPayment",
        operation_summary="Obter pagamento por ID",
        operation_description="Retorna os dados completos de um pagamento.",
        tags=["Pagamentos"],
        responses={
            200: openapi.Response(
                description="Pagamento encontrado.",
                schema=OrderPaymentResponseSerializer,
            ),
            404: openapi.Response(
                description="Pagamento não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def retrieve(self, request: Request, pk: Optional[str] = None) -> Response:
        payment = get_payment_by_id(pk, user=request.user)
        serializer = OrderPaymentResponseSerializer(payment)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="createPayment",
        operation_summary="Criar novo pagamento",
        operation_description=(
            "Cria uma nova tentativa de pagamento para um pedido.\n\n"
            "Campos obrigatórios:\n"
            "- `order` (ID do pedido)\n"
            "- `payment_method` (`pix`)\n\n"
            "A API integra automaticamente com o Pagar.me para gerar o QR Code PIX.\n"
            "O QR Code é retornado nos campos `pix_qr_code_payload` e `pix_qr_code_image_url`."
        ),
        tags=["Pagamentos"],
        request_body=OrderPaymentCreateSerializer,
        responses={
            201: openapi.Response(
                description="Pagamento criado com sucesso.",
                schema=OrderPaymentResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação ou pedido não está ativo.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Pedido não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def create(self, request: Request) -> Response:
        serializer = OrderPaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Verifica se o pedido pertence ao usuário
        order = serializer.validated_data["order"]
        if order.user != request.user:
            raise HttpError.not_found(
                message="Pedido não encontrado",
                code="order_not_found",
                details={},
            )

        payment_method = serializer.validated_data["payment_method"]

        # Por enquanto apenas PIX é suportado
        if payment_method != "pix":
            raise HttpError.bad_request(
                message="Apenas pagamento PIX é suportado no momento",
                code="payment_method_not_supported",
                details={"payment_method": payment_method},
            )

        try:
            payment = create_pix_payment(order=order)
        except HttpError as exc:
            raise exc

        out = OrderPaymentResponseSerializer(payment)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="updatePayment",
        operation_summary="Atualizar pagamento",
        operation_description=(
            "Atualiza parcialmente um pagamento.\n\n"
            "Campos imutáveis: `id`, `order`, `created_at`."
        ),
        tags=["Pagamentos"],
        request_body=OrderPaymentUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Pagamento atualizado com sucesso.",
                schema=OrderPaymentResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Pagamento não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def partial_update(self, request: Request, pk: Optional[str] = None) -> Response:
        payment = get_payment_by_id(pk, user=request.user)

        serializer = OrderPaymentUpdateSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        try:
            payment = update_payment(payment, **serializer.validated_data)
        except HttpError as exc:
            raise exc

        out = OrderPaymentResponseSerializer(payment)
        return Response(out.data)

    @swagger_auto_schema(
        operation_id="markPaymentAsPaid",
        operation_summary="Marcar pagamento como pago",
        operation_description=(
            "Marca um pagamento como pago e atualiza o status do pedido.\n\n"
            "Este endpoint é tipicamente chamado pelo webhook do gateway de pagamento."
        ),
        tags=["Pagamentos"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "amount_paid": openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    description="Valor efetivamente pago em centavos.",
                ),
                "gateway_transaction_id": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="ID da transação no gateway.",
                ),
                "gateway_payload": openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description="Payload do gateway.",
                ),
            },
        ),
        responses={
            200: openapi.Response(
                description="Pagamento marcado como pago.",
                schema=OrderPaymentResponseSerializer,
            ),
            400: openapi.Response(
                description="Pagamento já está pago ou erro de validação.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Pagamento não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="mark-as-paid")
    def mark_as_paid(self, request: Request, pk: Optional[str] = None) -> Response:
        payment = get_payment_by_id(pk, user=request.user)

        try:
            payment = mark_payment_as_paid(
                payment,
                amount_paid=request.data.get("amount_paid"),
                gateway_transaction_id=request.data.get("gateway_transaction_id"),
                gateway_payload=request.data.get("gateway_payload"),
            )
        except HttpError as exc:
            raise exc

        out = OrderPaymentResponseSerializer(payment)
        return Response(out.data)

    @swagger_auto_schema(
        operation_id="markPaymentAsFailed",
        operation_summary="Marcar pagamento como falho",
        operation_description="Marca um pagamento como falho.",
        tags=["Pagamentos"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "error_code": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Código de erro do gateway.",
                ),
                "error_message": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Mensagem de erro.",
                ),
                "gateway_payload": openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description="Payload do gateway.",
                ),
            },
        ),
        responses={
            200: openapi.Response(
                description="Pagamento marcado como falho.",
                schema=OrderPaymentResponseSerializer,
            ),
            404: openapi.Response(
                description="Pagamento não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["post"], url_path="mark-as-failed")
    def mark_as_failed(self, request: Request, pk: Optional[str] = None) -> Response:
        payment = get_payment_by_id(pk, user=request.user)

        try:
            payment = mark_payment_as_failed(
                payment,
                error_code=request.data.get("error_code"),
                error_message=request.data.get("error_message"),
                gateway_payload=request.data.get("gateway_payload"),
            )
        except HttpError as exc:
            raise exc

        out = OrderPaymentResponseSerializer(payment)
        return Response(out.data)


class PagarmeWebhookView(APIView):
    """
    Endpoint para receber webhooks do Pagar.me.

    Este endpoint é público (sem autenticação) pois é chamado diretamente
    pelo Pagar.me quando ocorrem eventos de pagamento.
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    @swagger_auto_schema(
        operation_id="pagarmeWebhook",
        operation_summary="Webhook do Pagar.me",
        operation_description=(
            "Endpoint para receber notificações de webhook do Pagar.me.\n\n"
            "Este endpoint processa eventos como:\n"
            "- `order.paid` - Pedido pago\n"
            "- `order.payment_failed` - Pagamento do pedido falhou\n"
            "- `charge.paid` - Cobrança paga\n"
            "- `charge.payment_failed` - Cobrança falhou\n"
            "- `charge.refunded` - Cobrança reembolsada\n\n"
            "O Pagar.me espera uma resposta 200 para confirmar o recebimento."
        ),
        tags=["Webhooks"],
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "id": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="ID do webhook (hook_XXXXXXXXXXXXXXXX)",
                ),
                "type": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Tipo do evento (ex: order.paid, charge.paid)",
                ),
                "account": openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description="Dados da conta",
                ),
                "data": openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description="Dados do evento",
                ),
                "created_at": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Data de criação do webhook",
                ),
            },
        ),
        responses={
            200: openapi.Response(
                description="Webhook processado com sucesso",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "webhook_id": openapi.Schema(type=openapi.TYPE_STRING),
                        "event_type": openapi.Schema(type=openapi.TYPE_STRING),
                        "processed": openapi.Schema(type=openapi.TYPE_BOOLEAN),
                        "payment_id": openapi.Schema(type=openapi.TYPE_STRING),
                        "message": openapi.Schema(type=openapi.TYPE_STRING),
                    },
                ),
            ),
            400: openapi.Response(
                description="Payload inválido",
                schema=ErrorResponseSerializer,
            ),
            500: openapi.Response(
                description="Erro interno ao processar webhook",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def post(self, request: Request) -> Response:
        payload = request.data

        if not payload:
            logger.warning("Webhook recebido com payload vazio")
            return Response(
                {"error": "Payload vazio"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        webhook_id = payload.get("id", "unknown")
        event_type = payload.get("type", "unknown")

        logger.info(f"Webhook recebido: id={webhook_id}, type={event_type}")

        try:
            result = process_webhook(payload)
            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(f"Erro ao processar webhook {webhook_id}: {e}")
            return Response(
                {
                    "webhook_id": webhook_id,
                    "event_type": event_type,
                    "processed": False,
                    "error": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
