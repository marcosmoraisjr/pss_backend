from rest_framework import serializers

from app_raffles.models import Raffle
from .models import Order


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
    status = serializers.ChoiceField(
        choices=Order.Status.choices,
        required=False,
        help_text="Status do pedido. Padrão: pending.",
    )
    total_amount = serializers.IntegerField(
        min_value=1,
        help_text="Valor total do pedido em centavos.",
    )
    gateway_fee = serializers.IntegerField(
        required=False,
        min_value=0,
        help_text="Taxas cobradas pelo gateway em centavos.",
    )
    gateway_commission = serializers.IntegerField(
        required=False,
        min_value=0,
        help_text="Comissão total do gateway em centavos.",
    )
    amount_paid = serializers.IntegerField(
        required=False,
        min_value=0,
        allow_null=True,
        help_text="Valor efetivamente pago em centavos.",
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
    installments = serializers.IntegerField(
        required=False,
        min_value=1,
        allow_null=True,
        help_text="Número de parcelas.",
    )

    class Meta:
        model = Order
        fields = [
            "raffle",
            "tickets_quantity",
            "status",
            "payment_method",
            "payment_gateway",
            "total_amount",
            "gateway_fee",
            "amount_paid",
            "gateway_commission",
            "seller_commission_percent",
            "seller_commission_amount",
            "gateway_transaction_id",
            "gateway_payload",
            "card_last4",
            "card_brand",
            "card_holder_name",
            "installments",
            "pix_qr_code_payload",
            "pix_qr_code_image_url",
            "pix_expires_at",
            "paid_at",
            "expires_at",
        ]


class OrderSerializer(serializers.ModelSerializer):
    raffle = serializers.PrimaryKeyRelatedField(read_only=True)
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    ticket_numbers = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "raffle",
            "order_code",
            "status",
            "payment_method",
            "payment_gateway",
            "total_amount",
            "gateway_fee",
            "amount_paid",
            "gateway_commission",
            "seller_commission_percent",
            "seller_commission_amount",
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
            "paid_at",
            "expires_at",
            "ticket_numbers",
        ]
        read_only_fields = [
            "id",
            "user",
            "order_code",
            "created_at",
        ]

    def get_ticket_numbers(self, order: Order) -> list[int]:
        return [ticket.number for ticket in order.tickets.all().order_by("number")]
