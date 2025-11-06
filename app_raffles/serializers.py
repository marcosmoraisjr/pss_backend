# app_raffles/serializers.py
from rest_framework import serializers
from .models import Lottery, Raffle, RaffleNumber, Order, OrderItem, Payment


# ---------- Lottery ----------
class LotterySerializer(serializers.ModelSerializer):
    class Meta:
        model = Lottery
        fields = [
            "id",
            "name",
            "description",
            "start_date",
            "end_date",
        ]


# ---------- Raffle ----------
class RaffleWriteSerializer(serializers.ModelSerializer):
    """
    Serializer de entrada para criar/editar rifas.
    Suporta duas formas de geração:
      - Por faixa: number_min..number_max
      - Por dígitos: 'digits' (1..9)  -> min=0, max=10^digits - 1
    """
    digits = serializers.IntegerField(
        write_only=True, required=False, min_value=1, max_value=9,
        help_text="Opcional. Se informado, gera todos os números com 'digits' dígitos."
    )

    class Meta:
        model = Raffle
        fields = [
            "id",
            "lottery",
            "title",
            "description",
            "status",
            "number_min",
            "number_max",
            "ticket_price_cents",
            "max_tickets_per_user",
            "digits",  # campo virtual de entrada
        ]

    def validate(self, attrs):
        digits = attrs.get("digits", None)
        nmin = attrs.get("number_min", 0)
        nmax = attrs.get("number_max")
        price = attrs.get("ticket_price_cents")

        if price is None or price <= 0:
            raise serializers.ValidationError({"ticket_price_cents": "Deve ser > 0."})

        if digits is not None:
            if not (1 <= digits <= 9):
                raise serializers.ValidationError({"digits": "Deve estar entre 1 e 9."})
            # Ajusta coerentemente min/max para o modelo
            attrs["number_min"] = 0
            attrs["number_max"] = (10 ** digits) - 1
            return attrs

        # Caso não venha 'digits', valida faixa explícita
        if nmax is None:
            raise serializers.ValidationError({"number_max": "Campo obrigatório."})
        if nmin < 0:
            raise serializers.ValidationError({"number_min": "Deve ser >= 0."})
        if nmax < nmin:
            raise serializers.ValidationError({"number_max": "Deve ser >= number_min."})

        return attrs


class RaffleReadSerializer(serializers.ModelSerializer):
    """Serializer de saída para listar/detalhar rifas."""
    generated_numbers = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Raffle
        fields = [
            "id",
            "lottery",
            "title",
            "description",
            "status",
            "number_min",
            "number_max",
            "ticket_price_cents",
            "max_tickets_per_user",
            "created_at",
            "updated_at",
            "generated_numbers",
        ]


# ---------- RaffleNumber ----------
class RaffleNumberSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleNumber
        fields = [
            "id",
            "raffle",
            "number_value",
            "reserved_until",
            "sold_to_user",
        ]


# ---------- Order / OrderItem / Payment ----------
class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "order", "raffle_number"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "user", "status", "created_at", "expires_at", "items"]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "order",
            "provider",
            "provider_txid",
            "amount_cents",
            "paid_at",
            "details",
        ]
