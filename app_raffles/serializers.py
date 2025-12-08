# app_raffles/serializers.py
from django.contrib.auth import get_user_model
from rest_framework import serializers
from drf_yasg.utils import swagger_serializer_method

from app_raffles.models import Raffle, RaffleImage, RaffleSeller, RaffleTicket

User = get_user_model()


class RaffleImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleImage
        fields = ("id", "image", "is_cover", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class RaffleImageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RaffleImage
        fields = ("image", "is_cover")


class UserBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        # ajuste conforme seu User model (ex.: first_name/last_name)
        fields = ("id", "username", "email")


class RaffleCreateUpdateSerializer(serializers.ModelSerializer):
    max_tickets_per_user = serializers.IntegerField(
        required=False,
        allow_null=True,
        min_value=1,
        help_text="Máximo de bilhetes por usuário (opcional; vazio = sem limite por usuário)",
    )

    # agora obrigatório
    ends_at = serializers.DateTimeField(
        required=True,
        allow_null=False,
        help_text="Data/hora de término da rifa",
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
            "ends_at",
        ]


class RaffleSerializer(serializers.ModelSerializer):
    images = RaffleImageSerializer(many=True, read_only=True)

    # contagens calculadas
    participants_count = serializers.SerializerMethodField()
    tickets_sold = serializers.SerializerMethodField()

    # dados do vencedor
    winner_user = UserBasicSerializer(read_only=True)
    winner_user_id = serializers.SerializerMethodField()
    winner_number = serializers.IntegerField(
        read_only=True,
        required=False,
        allow_null=True,
    )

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
            "ends_at",
            "winner_number",
            "winner_user",
            "winner_user_id",
            "participants_count",
            "tickets_sold",
            "images",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
            "participants_count",
            "tickets_sold",
            "images",
            "winner_number",
            "winner_user",
            "winner_user_id",
        ]
        # ajuda o drf_yasg a marcar campos obrigatórios no schema
        swagger_schema_fields = {
            "required": [
                "id",
                "title",
                "slug",
                "ticket_price",
                "max_tickets",
                "status",
                "created_at",
                "updated_at",
                "ends_at",            # <-- adicionado aqui
                "participants_count",
                "tickets_sold",
                "images",
            ],
        }

    @swagger_serializer_method(serializer_or_field=serializers.IntegerField())
    def get_participants_count(self, obj) -> int:
        """
        Conta usuários distintos que compraram tickets.
        Ajuste 'tickets' caso o related_name do seu RaffleTicket seja diferente.
        """
        try:
            qs = getattr(obj, "tickets", None)
            if qs is None:
                return 0
            return qs.values("user_id").distinct().count()
        except Exception:
            return 0

    @swagger_serializer_method(serializer_or_field=serializers.IntegerField())
    def get_tickets_sold(self, obj) -> int:
        """
        Conta tickets vendidos. Se você tem um campo 'status' no ticket,
        ajuste o filtro abaixo (ex.: filter(status='purchased')).
        """
        try:
            qs = getattr(obj, "tickets", None)
            if qs is None:
                return 0
            return qs.count()
        except Exception:
            return 0

    @swagger_serializer_method(
        serializer_or_field=serializers.CharField(
            allow_null=True,
            required=False,
        )
    )
    def get_winner_user_id(self, obj):
        """
        Retorna o id do vencedor:
        - se houver FK winner_user -> retorna winner_user.id
        - se houver apenas campo winner_user_id -> tenta retornar esse atributo
        - senão None
        """
        winner = getattr(obj, "winner_user", None)
        if winner is not None:
            # winner pode ser um PK (int) ou objeto User
            try:
                return getattr(winner, "id", str(int(winner)))
            except Exception:
                return None

        if hasattr(obj, "winner_user_id"):
            return getattr(obj, "winner_user_id")

        return None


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
