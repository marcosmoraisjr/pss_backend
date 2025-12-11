from rest_framework import serializers

from app_raffles.models import Raffle
from app_orders.models.order_models import Order
from app_orders.models.order_payment_models import OrderPayment


# =============================================================================
# ORDER PAYMENT SERIALIZERS
# =============================================================================


class OrderPaymentCreateSerializer(serializers.ModelSerializer):
    """Serializer para criação de pagamentos."""

    order = serializers.PrimaryKeyRelatedField(
        queryset=Order.objects.all(),
        help_text="ID do pedido relacionado ao pagamento.",
    )
    payment_method = serializers.ChoiceField(
        choices=OrderPayment.PaymentMethod.choices,
        help_text="Meio de pagamento (pix, credit_card, boleto).",
    )
    amount = serializers.IntegerField(
        min_value=1,
        help_text="Valor da tentativa de pagamento em centavos.",
    )

    class Meta:
        model = OrderPayment
        fields = [
            "order",
            "payment_method",
            "payment_gateway",
            "amount",
            "gateway_transaction_id",
            "gateway_payload",
            "card_last4",
            "card_brand",
            "card_holder_name",
            "installments",
            "pix_qr_code_payload",
            "pix_qr_code_image_url",
            "pix_expires_at",
            "expires_at",
        ]


class OrderPaymentUpdateSerializer(serializers.Serializer):
    """Serializer para atualização de pagamentos."""

    status = serializers.ChoiceField(
        choices=OrderPayment.Status.choices,
        required=False,
        help_text="Status do pagamento.",
    )
    amount_paid = serializers.IntegerField(
        required=False,
        min_value=0,
        allow_null=True,
        help_text="Valor efetivamente pago em centavos.",
    )
    gateway_transaction_id = serializers.CharField(
        required=False,
        max_length=100,
        allow_null=True,
        allow_blank=True,
        help_text="ID da transação no gateway.",
    )
    gateway_payload = serializers.JSONField(
        required=False,
        allow_null=True,
        help_text="Payload bruto retornado pelo gateway.",
    )
    error_code = serializers.CharField(
        required=False,
        max_length=100,
        allow_null=True,
        allow_blank=True,
        help_text="Código de erro em caso de falha.",
    )
    error_message = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        help_text="Mensagem de erro em caso de falha.",
    )
    paid_at = serializers.DateTimeField(
        required=False,
        allow_null=True,
        help_text="Data/hora do pagamento.",
    )


class OrderPaymentResponseSerializer(serializers.Serializer):
    """
    Serializer de resposta para pagamentos.
    Todos os campos são explicitamente declarados com required=True para garantir
    que o OpenAPI gere tipos não-opcionais no cliente (heyapi).
    """

    id = serializers.UUIDField(required=True)
    order = serializers.UUIDField(required=True)
    status = serializers.CharField(required=True)
    payment_method = serializers.CharField(required=True)
    payment_gateway = serializers.CharField(required=True)
    amount = serializers.IntegerField(required=True)
    amount_paid = serializers.IntegerField(required=True, allow_null=True)
    gateway_transaction_id = serializers.CharField(required=True, allow_null=True)
    gateway_payload = serializers.JSONField(required=True, allow_null=True)
    error_code = serializers.CharField(required=True, allow_null=True)
    error_message = serializers.CharField(required=True, allow_null=True)
    card_last4 = serializers.CharField(required=True, allow_null=True)
    card_brand = serializers.CharField(required=True, allow_null=True)
    card_holder_name = serializers.CharField(required=True, allow_null=True)
    installments = serializers.IntegerField(required=True)
    pix_qr_code_payload = serializers.CharField(required=True, allow_null=True)
    pix_qr_code_image_url = serializers.URLField(required=True, allow_null=True)
    pix_expires_at = serializers.DateTimeField(required=True, allow_null=True)
    created_at = serializers.DateTimeField(required=True)
    updated_at = serializers.DateTimeField(required=True)
    paid_at = serializers.DateTimeField(required=True, allow_null=True)
    expires_at = serializers.DateTimeField(required=True, allow_null=True)

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "order": instance.order_id,
            "status": instance.status,
            "payment_method": instance.payment_method,
            "payment_gateway": instance.payment_gateway,
            "amount": instance.amount,
            "amount_paid": instance.amount_paid,
            "gateway_transaction_id": instance.gateway_transaction_id,
            "gateway_payload": instance.gateway_payload,
            "error_code": instance.error_code,
            "error_message": instance.error_message,
            "card_last4": instance.card_last4,
            "card_brand": instance.card_brand,
            "card_holder_name": instance.card_holder_name,
            "installments": instance.installments,
            "pix_qr_code_payload": instance.pix_qr_code_payload,
            "pix_qr_code_image_url": instance.pix_qr_code_image_url,
            "pix_expires_at": instance.pix_expires_at,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
            "paid_at": instance.paid_at,
            "expires_at": instance.expires_at,
        }


# =============================================================================
# ORDER SERIALIZERS
# =============================================================================


class OrderCreateSerializer(serializers.Serializer):
    """Serializer para criação de pedidos."""

    raffle = serializers.PrimaryKeyRelatedField(
        queryset=Raffle.objects.all(),
        help_text="ID da rifa relacionada ao pedido.",
    )
    tickets_quantity = serializers.IntegerField(
        min_value=1,
        help_text="Quantidade de bilhetes a reservar para o pedido.",
    )
    total_amount = serializers.IntegerField(
        min_value=1,
        help_text="Valor total do pedido em centavos.",
    )
    seller_commission_percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        allow_null=True,
        help_text="Percentual de comissão do vendedor.",
    )
    seller_commission_amount = serializers.IntegerField(
        required=False,
        min_value=0,
        default=0,
        help_text="Valor da comissão do vendedor em centavos.",
    )
    expires_at = serializers.DateTimeField(
        required=False,
        allow_null=True,
        help_text="Data de expiração do pedido.",
    )


class OrderUpdateSerializer(serializers.Serializer):
    """Serializer para atualização de pedidos."""

    status = serializers.ChoiceField(
        choices=Order.Status.choices,
        required=False,
        help_text="Status do pedido.",
    )
    total_amount = serializers.IntegerField(
        required=False,
        min_value=1,
        help_text="Valor total do pedido em centavos.",
    )
    seller_commission_percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        allow_null=True,
        help_text="Percentual de comissão do vendedor.",
    )
    seller_commission_amount = serializers.IntegerField(
        required=False,
        min_value=0,
        help_text="Valor da comissão do vendedor em centavos.",
    )
    paid_at = serializers.DateTimeField(
        required=False,
        allow_null=True,
        help_text="Data/hora do pagamento.",
    )
    expires_at = serializers.DateTimeField(
        required=False,
        allow_null=True,
        help_text="Data de expiração do pedido.",
    )


class OrderResponseSerializer(serializers.Serializer):
    """
    Serializer de resposta para pedidos.
    Todos os campos são explicitamente declarados com required=True para garantir
    que o OpenAPI gere tipos não-opcionais no cliente (heyapi).
    """

    id = serializers.UUIDField(required=True)
    id_code = serializers.IntegerField(required=True, allow_null=True)
    user = serializers.UUIDField(required=True)
    raffle = serializers.UUIDField(required=True)
    order_code = serializers.CharField(required=True)
    status = serializers.CharField(required=True)
    total_amount = serializers.IntegerField(required=True)
    seller_commission_percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=True,
        allow_null=True,
    )
    seller_commission_amount = serializers.IntegerField(required=True)
    created_at = serializers.DateTimeField(required=True)
    updated_at = serializers.DateTimeField(required=True)
    paid_at = serializers.DateTimeField(required=True, allow_null=True)
    expires_at = serializers.DateTimeField(required=True, allow_null=True)
    ticket_numbers = serializers.ListField(child=serializers.IntegerField(), required=True)
    payments = OrderPaymentResponseSerializer(many=True, required=True)

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "id_code": instance.id_code,
            "user": instance.user_id,
            "raffle": instance.raffle_id,
            "order_code": instance.order_code,
            "status": instance.status,
            "total_amount": instance.total_amount,
            "seller_commission_percent": instance.seller_commission_percent,
            "seller_commission_amount": instance.seller_commission_amount,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
            "paid_at": instance.paid_at,
            "expires_at": instance.expires_at,
            "ticket_numbers": [
                ticket.number for ticket in instance.tickets.all().order_by("number")
            ],
            "payments": OrderPaymentResponseSerializer(
                instance.payments.all(), many=True
            ).data,
        }
