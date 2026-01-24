# app_raffles/serializers.py
from django.contrib.auth import get_user_model
from rest_framework import serializers

from app_raffles.models import Raffle, RaffleImage, RaffleSeller, RaffleTicket

User = get_user_model()


# ============================================================================
# Response Serializers (campos obrigatórios para tipagem correta no heyapi)
# ============================================================================

class RaffleImageResponseSerializer(serializers.Serializer):
    """Serializer de resposta para RaffleImage com campos obrigatórios."""
    id = serializers.UUIDField(required=True)
    image = serializers.CharField(required=True)
    is_cover = serializers.BooleanField(required=True)
    created_at = serializers.DateTimeField(required=True)
    updated_at = serializers.DateTimeField(required=True)

    def to_representation(self, instance):
        request = self.context.get("request")
        image_url = f"/api/v1/raffles/{instance.raffle_id}/images/{instance.id}/file/"
        if request:
            image_url = request.build_absolute_uri(image_url)
        return {
            "id": instance.id,
            "image": image_url,
            "is_cover": instance.is_cover,
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
            "updated_at": instance.updated_at.isoformat() if instance.updated_at else None,
        }


class UserBasicResponseSerializer(serializers.Serializer):
    """Serializer de resposta para User básico com campos obrigatórios."""
    id = serializers.IntegerField(required=True)
    username = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)


class RaffleResponseSerializer(serializers.Serializer):
    """Serializer de resposta para Raffle com campos obrigatórios."""
    id = serializers.UUIDField(required=True)
    id_code = serializers.IntegerField(required=True, allow_null=True)
    title = serializers.CharField(required=True)
    description = serializers.CharField(required=True, allow_blank=True)
    slug = serializers.CharField(required=True)
    ticket_price = serializers.IntegerField(required=True)
    max_tickets = serializers.IntegerField(required=True)
    max_tickets_per_user = serializers.IntegerField(required=True, allow_null=True)
    digits_per_ticket = serializers.IntegerField(required=True)
    status = serializers.CharField(required=True)
    created_at = serializers.DateTimeField(required=True)
    updated_at = serializers.DateTimeField(required=True)
    ends_at = serializers.DateTimeField(required=True, allow_null=True)
    winner_number = serializers.IntegerField(required=True, allow_null=True)
    winner_user = UserBasicResponseSerializer(required=True, allow_null=True)
    winner_user_id = serializers.IntegerField(required=True, allow_null=True)
    participants_count = serializers.IntegerField(required=True)
    tickets_sold = serializers.IntegerField(required=True)
    images = RaffleImageResponseSerializer(many=True, required=True)

    def to_representation(self, instance):
        # winner_user
        winner_user_data = None
        winner_user_id = None
        winner = getattr(instance, "winner_user", None)
        if winner is not None:
            winner_user_data = {
                "id": winner.id,
                "username": winner.username,
                "email": winner.email,
            }
            winner_user_id = winner.id

        # images
        images_data = []
        images = getattr(instance, "images", None)
        request = self.context.get("request")
        if images is not None:
            for img in images.all():
                image_url = f"/api/v1/raffles/{instance.id}/images/{img.id}/file/"
                if request:
                    image_url = request.build_absolute_uri(image_url)
                images_data.append({
                    "id": img.id,
                    "image": image_url,
                    "is_cover": img.is_cover,
                    "created_at": img.created_at.isoformat() if img.created_at else None,
                    "updated_at": img.updated_at.isoformat() if img.updated_at else None,
                })

        # participants_count
        participants_count = 0
        tickets_sold = 0
        tickets = getattr(instance, "tickets", None)
        if tickets is not None:
            participants_count = tickets.values("user_id").distinct().count()
            tickets_sold = tickets.count()

        return {
            "id": instance.id,
            "id_code": instance.id_code,
            "title": instance.title,
            "description": instance.description or "",
            "slug": instance.slug,
            "ticket_price": instance.ticket_price,
            "max_tickets": instance.max_tickets,
            "max_tickets_per_user": instance.max_tickets_per_user,
            "digits_per_ticket": instance.digits_per_ticket,
            "status": instance.status,
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
            "updated_at": instance.updated_at.isoformat() if instance.updated_at else None,
            "ends_at": instance.ends_at.isoformat() if instance.ends_at else None,
            "winner_number": instance.winner_number,
            "winner_user": winner_user_data,
            "winner_user_id": winner_user_id,
            "participants_count": participants_count,
            "tickets_sold": tickets_sold,
            "images": images_data,
        }


class RaffleSellerResponseSerializer(serializers.Serializer):
    """Serializer de resposta para RaffleSeller com campos obrigatórios."""
    id = serializers.UUIDField(required=True)
    raffle = serializers.UUIDField(required=True)
    user = serializers.IntegerField(required=True)
    commission_percent = serializers.FloatField(required=True, allow_null=True)
    commission_fixed = serializers.IntegerField(required=True, allow_null=True)
    link_code = serializers.CharField(required=True)
    created_at = serializers.DateTimeField(required=True)
    seller_name = serializers.CharField(required=True)

    def to_representation(self, instance):
        # seller_name
        full_name = getattr(instance.user, "get_full_name", None)
        if callable(full_name):
            seller_name = full_name()
        else:
            seller_name = getattr(instance.user, "email", str(instance.user))

        return {
            "id": instance.id,
            "raffle": instance.raffle_id,
            "user": instance.user_id,
            "commission_percent": float(instance.commission_percent) if instance.commission_percent else None,
            "commission_fixed": instance.commission_fixed,
            "link_code": instance.link_code,
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
            "seller_name": seller_name or "",
        }


# ============================================================================
# Model Serializers (para criação/atualização)
# ============================================================================

class RaffleImageSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()

    class Meta:
        model = RaffleImage
        fields = ("id", "image", "is_cover", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def get_image(self, obj):
        request = self.context.get("request")
        image_url = f"/api/v1/raffles/{obj.raffle_id}/images/{obj.id}/file/"
        if request:
            image_url = request.build_absolute_uri(image_url)
        return image_url


class RaffleImageCreateSerializer(serializers.Serializer):
    image = serializers.ImageField(required=True)
    is_cover = serializers.BooleanField(required=False, default=False)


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
