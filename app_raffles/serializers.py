from rest_framework import serializers

from app_raffles.models.raffle_images import RaffleImage

from .models import Raffle


class RaffleCreateUpdateSerializer(serializers.ModelSerializer):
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
