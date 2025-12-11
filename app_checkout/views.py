from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from app_orders.models import OrderPayment
from app_orders.serializers import OrderPaymentResponseSerializer
from app_pagarme.exceptions import PagarmeError
from app_raffles.models import Raffle

from .serializers import CheckoutCreateSerializer, CheckoutResponseSerializer
from .services import CheckoutService


class CheckoutCreateView(APIView):
    """
    Cria um novo checkout (pedido + pagamento).
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Criar checkout",
        operation_description=(
            "Cria um pedido com pagamento PIX ou Cartão de Crédito. "
            "Para PIX, retorna o QR Code para pagamento. "
            "Para Cartão, processa o pagamento imediatamente."
        ),
        tags=["Checkout"],
        request_body=CheckoutCreateSerializer,
        responses={
            201: openapi.Response(
                description="Checkout criado com sucesso",
                schema=CheckoutResponseSerializer,
            ),
            400: openapi.Response(description="Dados inválidos"),
            404: openapi.Response(description="Rifa não encontrada"),
        },
    )
    def post(self, request):
        serializer = CheckoutCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        # Buscar rifa
        try:
            raffle = Raffle.objects.get(id=data["raffle_id"])
        except Raffle.DoesNotExist:
            return Response(
                {"detail": "Rifa não encontrada."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Validar se rifa está ativa
        if raffle.status != Raffle.Status.ACTIVE:
            return Response(
                {"detail": "Esta rifa não está disponível para compra."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Criar checkout
        service = CheckoutService()

        try:
            result = service.create_checkout(
                user=request.user,
                raffle=raffle,
                tickets_quantity=data["tickets_quantity"],
                payment_method=data["payment_method"],
                card_data=data.get("card"),
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except PagarmeError as e:
            return Response(
                {"detail": f"Erro no processamento do pagamento: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response_serializer = CheckoutResponseSerializer(result)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class PaymentDetailView(APIView):
    """
    Retorna os detalhes de um pagamento pelo ID.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Buscar pagamento por ID",
        operation_description="Retorna os detalhes completos de um pagamento.",
        tags=["Checkout"],
        responses={
            200: openapi.Response(
                description="Dados do pagamento",
                schema=OrderPaymentResponseSerializer,
            ),
            404: openapi.Response(description="Pagamento não encontrado"),
        },
    )
    def get(self, request, payment_id):
        try:
            payment = OrderPayment.objects.select_related("order").get(id=payment_id)
        except OrderPayment.DoesNotExist:
            return Response(
                {"detail": "Pagamento não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Verificar se o pagamento pertence ao usuário
        if payment.order.user_id != request.user.id:
            return Response(
                {"detail": "Pagamento não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = OrderPaymentResponseSerializer(payment)
        return Response(serializer.data)
