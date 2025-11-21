from rest_framework import serializers

from app_core.types.pagination import PaginationSerializer

from .models import Raffle, RaffleImage


class RaffleImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleImage
        fields = (
            "id",
            "image_url",
            "sort_order",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class RaffleBaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Raffle
        fields = (
            "id",
            "title",
            "slug",
            "description",
            "ticket_price",
            "max_tickets",
            "max_tickets_per_user",
            "draw_at",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "slug", "created_at", "updated_at")


class RaffleWriteSerializer(RaffleBaseSerializer):
    class Meta(RaffleBaseSerializer.Meta):
        read_only_fields = ("id", "slug", "created_at", "updated_at")


class RaffleReadSerializer(RaffleBaseSerializer):
    images = RaffleImageSerializer(
        many=True,
        read_only=True,
        help_text="Lista de imagens associadas à rifa em ordem de exibição.",
    )

    class Meta(RaffleBaseSerializer.Meta):
        fields = RaffleBaseSerializer.Meta.fields + ("images",)



class PaginatedRaffleListSerializer(serializers.Serializer):
    pagination = PaginationSerializer()
    raffles = RaffleReadSerializer(many=True)
