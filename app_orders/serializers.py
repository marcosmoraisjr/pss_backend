from rest_framework import serializers
from app_raffles.models import Raffle
from .models import Order, Payment



######################################################
################# ORDER PAYMENTS #####################
######################################################
class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "attempt_number",
            "status",
            "payment_method",
            "amount",
            "gateway_fee",
            "gateway_commission",
            "seller_commission_percent",
            "seller_commission_amount",
            "payment_gateway",
            "gateway_transaction_id",
            "gateway_payload",
            "card_last4",
            "card_brand",
            "card_holder_name",
            "installments",
            "pix_qr_code_payload",
            "pix_qr_code_image_url",
            "pix_expires_at",
            "created_at",
            "updated_at",
            "paid_at",
        ]
        read_only_fields = [
            "id",
            "attempt_number",
            "created_at",
            "updated_at",
            "paid_at",
        ]

class CreatePaymentAttemptSerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(choices=["pix", "credit_card"])
    installments = serializers.IntegerField(required=False, min_value=1)
    card_token = serializers.CharField(required=False, allow_blank=True)



######################################################
###################### ORDER #########################
######################################################

class OrderCreateUpdateSerializer(serializers.ModelSerializer):
    raffle = serializers.PrimaryKeyRelatedField(
        queryset=Raffle.objects.all(),
        help_text="ID da rifa relacionada ao pedido.",
    )
    tickets_quantity = serializers.IntegerField(
        min_value=1,
        write_only=True,
        help_text="Quantidade de bilhetes a reservar para o pedido.",
    )
    payment_method = serializers.ChoiceField(
        choices=Payment.PaymentMethod.choices,
        help_text="Meio de pagamento (`pix` ou `credit_card`).",
    )
    payment_gateway = serializers.CharField(
        help_text="Identificador do gateway (ex.: `pagarme`).",
    )
    seller_code = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Código/link do vendedor (opcional).",
    )
    card_token = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Token do cartão (obrigatório se `payment_method=credit_card`).",
    )
    installments = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
        help_text="Número de parcelas (obrigatório se `payment_method=credit_card`).",
    )

    class Meta:
        model = Order
        fields = [
            "raffle",
            "tickets_quantity",
            "payment_method",
            "payment_gateway",
            "seller_code",
            "card_token",
            "installments",
        ]

    def validate(self, attrs):
        payment_method = attrs.get("payment_method")
        card_token = attrs.get("card_token")
        installments = attrs.get("installments")

        if payment_method == Payment.PaymentMethod.CREDIT_CARD:
            if not card_token:
                raise serializers.ValidationError(
                    {"card_token": "Obrigatório para pagamento com cartão de crédito."}
                )
            if installments is None:
                raise serializers.ValidationError(
                    {"installments": "Obrigatório para pagamento com cartão de crédito."}
                )
        return attrs

class OrderSerializer(serializers.ModelSerializer):
    raffle = serializers.PrimaryKeyRelatedField(read_only=True)
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    ticket_numbers = serializers.SerializerMethodField()
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "raffle",
            "order_code",
            "status",
            "total_amount",
            "seller_commission_percent",
            "seller_commission_amount",
            "created_at",
            "paid_at",
            "expires_at",
            "ticket_numbers",
            "payments",
        ]
        read_only_fields = [
            "id",
            "user",
            "order_code",
            "created_at",
        ]

    def get_ticket_numbers(self, order: Order) -> list[int]:
        return [ticket.number for ticket in order.tickets.all().order_by("number")]
