from rest_framework import serializers
from .models import Lottery, Raffle, RaffleNumber


class LotterySerializer(serializers.ModelSerializer):
    class Meta:
        model = Lottery
        fields = [
            "id",
            "name",
            "description",
            "start_date",
            "end_date",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_by", "created_at", "updated_at"]


class RaffleWriteSerializer(serializers.ModelSerializer):
    digits = serializers.IntegerField(write_only=True, required=False, min_value=1, max_value=9)

    class Meta:
        model = Raffle
        fields = [
            "id",
            "lottery",
            "title",
            "description",
            "category",
            "image_1",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "digits",
            "number_min",
            "number_max",
            "ticket_price_cents",
            "max_tickets_per_user",
            "start_date",
            "end_date",
            "status",
            "winner_number",
            "winner_user",
            "created_by",
        ]
        read_only_fields = ["number_min", "number_max", "created_by"]

    def validate(self, attrs):
        image_1 = attrs.get("image_1") or (self.instance and self.instance.image_1)
        if not image_1:
            raise serializers.ValidationError({"image_1": "Pelo menos uma imagem (image_1) é obrigatória."})
        if attrs.get("ticket_price_cents", 0) <= 0:
            raise serializers.ValidationError({"ticket_price_cents": "Deve ser maior que 0."})

        start, end = attrs.get("start_date"), attrs.get("end_date")
        if start and end and end <= start:
            raise serializers.ValidationError({"end_date": "A data de encerramento deve ser posterior ao início."})

        digits = attrs.get("digits")
        if digits:
            attrs["number_min"] = 0
            attrs["number_max"] = (10 ** int(digits)) - 1

        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            validated_data["created_by"] = request.user
        raffle = Raffle(**validated_data)
        raffle.full_clean()
        raffle.save()
        return raffle


class RaffleReadSerializer(serializers.ModelSerializer):
    digits = serializers.SerializerMethodField()
    generated_numbers = serializers.SerializerMethodField()
    range_formatted = serializers.SerializerMethodField()

    class Meta:
        model = Raffle
        fields = "__all__"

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
    formatted = serializers.SerializerMethodField()

    class Meta:
        model = RaffleNumber
        fields = ["id", "raffle", "number_value", "formatted", "reserved_until", "sold_to_user"]

    def get_formatted(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
