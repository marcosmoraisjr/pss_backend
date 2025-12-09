from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from .models import Avatar

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    # Campos extras que vão e voltam no mesmo payload do user
    avatar = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
    )
    cpf = serializers.CharField(
        required=False,  # DRF: não obriga no PATCH parcial
        allow_blank=False,
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_staff",
            "is_active",
            "avatar",   # <- extra
            "cpf",      # <- extra
            "password",
        )
        extra_kwargs = {
            "password": {"write_only": True, "required": True},
            "id": {"read_only": True},
            "is_staff": {"read_only": True},
            "is_active": {"read_only": True},
        }

    # ---------- helpers internos ----------

    def _get_or_create_avatar(self, user):
        avatar_obj, _ = Avatar.objects.get_or_create(user=user)
        return avatar_obj

    # ---------- representações ----------

    def to_representation(self, instance):
        """
        Inclui avatar (path) e cpf SEMPRE no retorno.
        """
        data = super().to_representation(instance)

        avatar_obj = getattr(instance, "avatar", None)

        data["avatar"] = None
        data["cpf"] = None

        if avatar_obj is not None:
            data["avatar"] = avatar_obj.avatar or None
            data["cpf"] = avatar_obj.cpf or None

        return data

    # ---------- write (create / update) ----------

    def create(self, validated_data):
        avatar_path = validated_data.pop("avatar", None)
        cpf = validated_data.pop("cpf", None)

        password = validated_data.pop("password", None)
        user = User.objects.create_user(password=password, **validated_data)

        # Cria/atualiza perfil Avatar
        avatar_obj = self._get_or_create_avatar(user)

        if cpf is not None:
            avatar_obj.cpf = cpf
        if avatar_path is not None:
            avatar_obj.avatar = avatar_path

        # Se você quer realmente exigir CPF no create, pode validar aqui:
        if not avatar_obj.cpf:
            raise serializers.ValidationError({"cpf": "CPF é obrigatório."})

        avatar_obj.save()

        return user

    def update(self, instance, validated_data):
        avatar_path = validated_data.pop("avatar", None)
        cpf = validated_data.pop("cpf", None)

        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)

        if password:
            user.set_password(password)
            user.save()

        avatar_obj = self._get_or_create_avatar(user)

        # Só atualiza o que veio no payload
        if cpf is not None:
            avatar_obj.cpf = cpf
        if avatar_path is not None:
            avatar_obj.avatar = avatar_path

        avatar_obj.save()

        return user

class UserResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    is_staff = serializers.BooleanField()
    is_active = serializers.BooleanField()

    avatar = serializers.CharField(allow_null=True)
    cpf = serializers.CharField(allow_null=True)


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = "__all__"
