#app_rafles/serializers.py
from rest_framework import serializers
from app_raffles.models import Raffle
from app_raffles.models import RaffleImage
from app_raffles.models import RaffleSeller


class RaffleCreateUpdateSerializer(serializers.ModelSerializer):
    max_tickets_per_user = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        help_text="Máximo de bilhetes por usuário (opcional; vazio = sem limite por usuário)",
    )
    
    class Meta:
        model = Raffle
        fields = [
            "title",
            "description",
            "ticket_price",
            "max_tickets",
            "max_tickets_per_user",
            "status",
        ]


class RaffleImageSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    image = serializers.ImageField()
    is_cover = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class RaffleImageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleImage
        fields = [
            "image",
            "is_cover",
        ]


class RaffleSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    slug = serializers.SlugField()
    ticket_price = serializers.IntegerField()
    max_tickets = serializers.IntegerField()
    max_tickets_per_user = serializers.IntegerField(allow_null=True)
    status = serializers.ChoiceField(choices=Raffle.Status.choices)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    participants_count = serializers.IntegerField()
    tickets_sold = serializers.IntegerField()
    images = RaffleImageSerializer(many=True)


class RaffleSellerSerializer(serializers.ModelSerializer):
    seller_name = serializers.SerializerMethodField()

    class Meta:
        model = RaffleSeller
        fields = [
            "id",
            "raffle",
            "user",
            "commission_percent",
            "commission_fixed",
            "link_code",
            "created_at",
            "seller_name",
        ]
        read_only_fields = ["id", "link_code", "created_at"]

    def get_seller_name(self, obj) -> str:
        full_name = getattr(obj.user, "get_full_name", None)
        if callable(full_name):
            return full_name()
        return getattr(obj.user, "email", str(obj.user))


class RaffleSellerCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleSeller
        fields = [
            "user",
            "commission_percent",
            "commission_fixed",
        ]
