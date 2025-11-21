# app_raffles/serializers.py
from decimal import Decimal, InvalidOperation
from rest_framework import serializers
from django.db import transaction

from .models import Raffle, RaffleNumber

class RaffleWriteSerializer(serializers.ModelSerializer):
    digits = serializers.IntegerField(
        required=False, min_value=1, max_value=9,
        label="Quantidade de dígitos",
        help_text="Define a largura dos números; é recalculado automaticamente com base no número máximo."
    )

    class Meta:
        model = Raffle
        fields = [
            "id", "title", "description", "category",
            "image_1", "image_2", "image_3", "image_4", "image_5",
            "digits", "number_min", "number_max",
            "ticket_price", "max_tickets_per_user",
            "start_date", "end_date", "status",
            "winner_number", "winner_user",
            "created_by", "created_at", "updated_at",
        ]
        read_only_fields = ["created_by", "created_at", "updated_at"]

    def _normalize_decimal(self, value):
        """
        Garante que o valor é Decimal. Aceita strings com vírgula (formato brasileiro).
        """
        if value is None:
            return None
        if isinstance(value, Decimal):
            return value
        if isinstance(value, str):
            # aceita "1,50" -> "1.50"
            v = value.replace(",", ".").strip()
            try:
                return Decimal(v)
            except (InvalidOperation, ValueError):
                raise serializers.ValidationError({"ticket_price": "Valor inválido para ticket_price."})
        try:
            return Decimal(value)
        except (InvalidOperation, ValueError, TypeError):
            raise serializers.ValidationError({"ticket_price": "Valor inválido para ticket_price."})

    def validate(self, attrs):
        # ticket_price: precisa ser > 0
        price = attrs.get("ticket_price", None)
        if price is None and self.instance:
            price = getattr(self.instance, "ticket_price", None)

        price_dec = self._normalize_decimal(price)
        if price_dec is None or price_dec <= 0:
            raise serializers.ValidationError({"ticket_price": "Deve ser maior que 0."})

        # number_min / number_max
        mn = attrs.get("number_min", getattr(self.instance, "number_min", None))
        mx = attrs.get("number_max", getattr(self.instance, "number_max", None))

        if mn is None or mx is None:
            raise serializers.ValidationError({"number_max": "Informe número mínimo e máximo."})

        try:
            mn_i = int(mn)
            mx_i = int(mx)
        except (TypeError, ValueError):
            raise serializers.ValidationError({"number_max": "Número mínimo/máximo inválido."})

        if mn_i > mx_i:
            raise serializers.ValidationError({"number_max": "O número máximo deve ser maior ou igual ao mínimo."})

        # Recalcula digits automaticamente baseado no number_max
        attrs["digits"] = len(str(int(mx_i)))
        # garante que ticket_price no attrs seja Decimal
        attrs["ticket_price"] = price_dec
        return attrs

    def _save_and_sync(self, instance: Raffle) -> Raffle:
        """
        Salva o modelo com proteção transacional, chamando full_clean() antes.
        Retorna a instância salva.
        """
        with transaction.atomic():
            instance.full_clean()
            instance.save()
        return instance

    def create(self, validated_data):
        request = self.context.get("request", None)
        if request and getattr(request, "user", None) and request.user.is_authenticated:
            validated_data["created_by"] = request.user
        raffle = Raffle(**validated_data)
        return self._save_and_sync(raffle)

    def update(self, instance, validated_data):
        # não permitir sobrescrever created_by via payload
        validated_data.pop("created_by", None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        return self._save_and_sync(instance)


class RaffleReadSerializer(serializers.ModelSerializer):
    digits = serializers.SerializerMethodField(label="Quantidade de dígitos")
    generated_numbers = serializers.SerializerMethodField(label="Bilhetes gerados")
    range_formatted = serializers.SerializerMethodField(label="Intervalo formatado")

    class Meta:
        model = Raffle
        fields = [
            "id", "title", "description", "category",
            "image_1", "image_2", "image_3", "image_4", "image_5",
            "digits", "number_min", "number_max", "range_formatted",
            "ticket_price", "max_tickets_per_user",
            "start_date", "end_date", "status",
            "winner_number", "winner_user",
            "created_by", "created_at", "updated_at",
            "generated_numbers",
        ]

    def get_digits(self, obj):
        # Prefere o valor já salvo no modelo; senão calcula a partir de number_max
        try:
            if getattr(obj, "digits", None):
                return int(obj.digits)
            return len(str(int(obj.number_max))) if obj.number_max is not None else None
        except Exception:
            return None

    def get_generated_numbers(self, obj):
        # Atenção: isso executa COUNT no DB
        try:
            return obj.numbers.count()
        except Exception:
            return 0

    def get_range_formatted(self, obj):
        try:
            return f"{obj.format_number(obj.number_min)}–{obj.format_number(obj.number_max)}"
        except Exception:
            return f"{obj.number_min}–{obj.number_max}"


class RaffleNumberSerializer(serializers.ModelSerializer):
    formatted = serializers.SerializerMethodField(label="Número formatado")
    status = serializers.SerializerMethodField(label="Status")

    class Meta:
        model = RaffleNumber
        fields = [
            "id", "raffle", "number_value", "formatted",
            "reserved_until", "sold_to_user", "status",
        ]

    def get_formatted(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)

    def get_status(self, obj):
        if obj.is_sold:
            return "Vendido"
        if obj.is_reserved:
            return "No carrinho"
        return "Livre"
