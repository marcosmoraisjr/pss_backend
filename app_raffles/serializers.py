from rest_framework import serializers

from app_raffles.models import RaffleImage
from app_raffles.models import RaffleSeller

from app_raffles.models import Raffle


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
        
class RaffleImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleImage
        fields = [
            "id",
            "image",
            "is_cover",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        
class RaffleImageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleImage
        fields = [
            "image",
            "is_cover",
        ]

class RaffleSerializer(serializers.ModelSerializer):
    images = RaffleImageSerializer(many=True, read_only=True)

    class Meta:
        model = Raffle
        fields = [
            "id",
            "title",
            "description",
            "slug",
            "ticket_price",
            "max_tickets",
            "max_tickets_per_user",
            "status",
            "created_at",
            "updated_at",
            "images",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]
        
        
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
