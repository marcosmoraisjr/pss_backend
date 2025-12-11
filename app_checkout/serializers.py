from rest_framework import serializers

from app_orders.serializers import OrderPaymentResponseSerializer


# =============================================================================
# REQUEST SERIALIZERS
# =============================================================================


class CreditCardSerializer(serializers.Serializer):
    """Dados do cartão de crédito para checkout."""

    number = serializers.CharField(
        min_length=13,
        max_length=19,
        help_text="Número do cartão (13-19 dígitos).",
    )
    holder_name = serializers.CharField(
        max_length=64,
        help_text="Nome impresso no cartão.",
    )
    exp_month = serializers.IntegerField(
        min_value=1,
        max_value=12,
        help_text="Mês de expiração (1-12).",
    )
    exp_year = serializers.IntegerField(
        min_value=24,
        max_value=99,
        help_text="Ano de expiração (2 dígitos, ex: 25).",
    )
    cvv = serializers.CharField(
        min_length=3,
        max_length=4,
        help_text="Código de segurança (3-4 dígitos).",
    )
    installments = serializers.IntegerField(
        min_value=1,
        max_value=12,
        default=1,
        help_text="Número de parcelas (1-12).",
    )


class CheckoutCreateSerializer(serializers.Serializer):
    """Serializer para criação de checkout (pedido + pagamento)."""

    PAYMENT_METHOD_CHOICES = [
        ("pix", "PIX"),
        ("credit_card", "Cartão de Crédito"),
    ]

    raffle_id = serializers.UUIDField(
        help_text="ID da rifa.",
    )
    tickets_quantity = serializers.IntegerField(
        min_value=1,
        help_text="Quantidade de bilhetes a comprar.",
    )
    payment_method = serializers.ChoiceField(
        choices=PAYMENT_METHOD_CHOICES,
        help_text="Método de pagamento: 'pix' ou 'credit_card'.",
    )
    card = CreditCardSerializer(
        required=False,
        help_text="Dados do cartão (obrigatório se payment_method = 'credit_card').",
    )

    def validate(self, attrs):
        payment_method = attrs.get("payment_method")
        card = attrs.get("card")

        if payment_method == "credit_card" and not card:
            raise serializers.ValidationError(
                {"card": "Dados do cartão são obrigatórios para pagamento com cartão de crédito."}
            )

        return attrs


# =============================================================================
# RESPONSE SERIALIZERS
# =============================================================================


class CheckoutOrderResponseSerializer(serializers.Serializer):
    """Dados essenciais do pedido no response do checkout."""

    id = serializers.UUIDField(required=True)
    order_code = serializers.CharField(required=True)
    status = serializers.CharField(required=True)
    total_amount = serializers.IntegerField(required=True)
    ticket_numbers = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
    )
    created_at = serializers.DateTimeField(required=True)
    expires_at = serializers.DateTimeField(required=True, allow_null=True)

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "order_code": instance.order_code,
            "status": instance.status,
            "total_amount": instance.total_amount,
            "ticket_numbers": [
                ticket.number for ticket in instance.tickets.all().order_by("number")
            ],
            "created_at": instance.created_at,
            "expires_at": instance.expires_at,
        }


class CheckoutResponseSerializer(serializers.Serializer):
    """Response completo do checkout."""

    order = CheckoutOrderResponseSerializer(required=True)
    payment = OrderPaymentResponseSerializer(required=True)

    def to_representation(self, instance):
        return {
            "order": CheckoutOrderResponseSerializer(instance["order"]).data,
            "payment": OrderPaymentResponseSerializer(instance["payment"]).data,
        }
