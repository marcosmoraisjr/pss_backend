# app_raffles/serializers.py
from django.contrib.auth import get_user_model
from rest_framework import serializers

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
    # contagens calculadas (garante retorno mesmo sem annotate no queryset)
    participants_count = serializers.SerializerMethodField()
    tickets_sold = serializers.SerializerMethodField()

    # tentativa segura de expor vencedor:
    winner_user = UserBasicSerializer(read_only=True)  # funciona se for FK
    winner_user_id = serializers.SerializerMethodField()  # sempre tenta retornar um id (ou None)
    winner_number = serializers.IntegerField(read_only=True)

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

    def get_participants_count(self, obj):
        """
        Conta usuários distintos que compraram tickets.
        Ajuste 'tickets' caso o related_name do seu RaffleTicket seja diferente.
        """
        try:
            # evita erro se related_name for outro
            qs = getattr(obj, "tickets", None)
            if qs is None:
                return 0
            # conta usuários distintos que possuem tickets
            return qs.values("user_id").distinct().count()
        except Exception:
            return 0

    def get_tickets_sold(self, obj):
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

    def get_winner_user_id(self, obj):
        """
        Retorna o id do vencedor:
        - se houver FK winner_user -> retorna winner_user.id
        - se houver apenas campo winner_user_id -> tenta retornar esse atributo
        - senão None
        """
        # tentativa padrão: FK
        winner = getattr(obj, "winner_user", None)
        if winner is not None:
            # winner pode ser um PK (int) ou objeto User
            try:
                return getattr(winner, "id", int(winner))
            except Exception:
                return None

        # fallback: atributo direto winner_user_id
        if hasattr(obj, "winner_user_id"):
            return getattr(obj, "winner_user_id")

        # sem informação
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
