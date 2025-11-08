from rest_framework import serializers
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
            "ticket_price_cents", "max_tickets_per_user",
            "start_date", "end_date", "status",
            "winner_number", "winner_user",
            "created_by", "created_at", "updated_at",
        ]
        read_only_fields = ["created_by", "created_at", "updated_at"]

    def validate(self, attrs):
        # Preço > 0
        if attrs.get("ticket_price_cents", 0) <= 0:
            raise serializers.ValidationError({"ticket_price_cents": "Deve ser maior que 0."})

        # Range coerente
        mn = attrs.get("number_min", getattr(self.instance, "number_min", 0))
        mx = attrs.get("number_max", getattr(self.instance, "number_max", None))
        if mx is None or mn is None:
            raise serializers.ValidationError({"number_max": "Informe número mínimo e máximo."})
        if mn > mx:
            raise serializers.ValidationError({"number_max": "O número máximo deve ser maior ou igual ao mínimo."})

        # Ajuste automático de digits pelo tamanho do máximo
        attrs["digits"] = len(str(int(mx)))
        return attrs

    def _save_and_sync(self, instance: Raffle) -> Raffle:
        instance.full_clean()
        instance.save()  # save() já chama sync_numbers_to_range(), exceto se cancelada
        return instance

    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            validated_data["created_by"] = request.user
        raffle = Raffle(**validated_data)
        return self._save_and_sync(raffle)

    def update(self, instance, validated_data):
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
            "ticket_price_cents", "max_tickets_per_user",
            "start_date", "end_date", "status",
            "winner_number", "winner_user",
            "created_by", "created_at", "updated_at",
            "generated_numbers",
        ]

    def get_digits(self, obj):
        return len(str(obj.number_max)) if obj.number_max else None

    def get_generated_numbers(self, obj):
        return obj.numbers.count()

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
