from rest_framework import serializers

from app_raffles.models import Raffle
from app_raffles.serializers import RaffleResponseSerializer
from app_checkout.models import Checkout


# =============================================================================
# CHECKOUT SERIALIZERS
# =============================================================================


class CheckoutCreateSerializer(serializers.Serializer):
    """Serializer para criação de checkout (reserva temporária)."""

    raffle = serializers.PrimaryKeyRelatedField(
        queryset=Raffle.objects.all(),
        help_text="ID da rifa.",
    )
    tickets_quantity = serializers.IntegerField(
        min_value=1,
        help_text="Quantidade de bilhetes a reservar.",
    )


class CheckoutResponseSerializer(serializers.Serializer):
    """
    Serializer de resposta para checkout.
    Todos os campos são explicitamente declarados com required=True para garantir
    que o OpenAPI gere tipos não-opcionais no cliente (heyapi).
    """

    id = serializers.UUIDField(required=True)
    id_code = serializers.IntegerField(required=True, allow_null=True)
    user = serializers.IntegerField(required=True)
    raffle = serializers.UUIDField(required=True)
    raffle_detail = RaffleResponseSerializer(required=True)
    status = serializers.CharField(required=True)
    tickets_quantity = serializers.IntegerField(required=True)
    total_amount = serializers.IntegerField(required=True)
    order = serializers.UUIDField(required=True, allow_null=True)
    created_at = serializers.DateTimeField(required=True)
    updated_at = serializers.DateTimeField(required=True)
    expires_at = serializers.DateTimeField(required=True)
    completed_at = serializers.DateTimeField(required=True, allow_null=True)
    seconds_remaining = serializers.IntegerField(required=True)
    ticket_numbers = serializers.ListField(
        child=serializers.IntegerField(),
        required=True,
    )

    def to_representation(self, instance):
        return {
            "id": instance.id,
            "id_code": instance.id_code,
            "user": instance.user_id,
            "raffle": instance.raffle_id,
            "raffle_detail": RaffleResponseSerializer(instance.raffle).data,
            "status": instance.status,
            "tickets_quantity": instance.tickets_quantity,
            "total_amount": instance.total_amount,
            "order": instance.order_id,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at,
            "expires_at": instance.expires_at,
            "completed_at": instance.completed_at,
            "seconds_remaining": instance.seconds_remaining,
            "ticket_numbers": [
                ticket.number for ticket in instance.tickets.all().order_by("number")
            ],
        }
