# app_users/serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from .models import UserProfile

User = get_user_model()


class UserBaseSerializer(serializers.ModelSerializer):
    cpf = serializers.CharField(
        source="profile.cpf",
        required=True,
        allow_blank=False,
    )

    # 🔒 Campos obrigatórios (Swagger vai marcar como required)
    email = serializers.EmailField(required=True, allow_blank=False)
    first_name = serializers.CharField(required=True, allow_blank=False)
    last_name = serializers.CharField(required=True, allow_blank=False)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "cpf",
            "is_staff",
            "is_active",
        )
        extra_kwargs = {
            "id": {"read_only": True},
            "is_staff": {"read_only": True},
            "is_active": {"read_only": True},
            # se você não quiser que o cliente envie username,
            # pode deixar read_only ou gerar baseado no email no create()
            # "username": {"read_only": True},
        }


class UserReadSerializer(UserBaseSerializer):
    """
    Serializer usado APENAS para resposta.
    Não tem senha, então o Swagger nunca vai
    mostrar password no schema de retorno.
    """
    class Meta(UserBaseSerializer.Meta):
        pass


class UserSerializer(UserBaseSerializer):
    """
    Serializer de escrita (create/update).
    Tem password somente para entrada (write_only).
    """

    class Meta(UserBaseSerializer.Meta):
        fields = UserBaseSerializer.Meta.fields + ("password",)
        extra_kwargs = {
            **UserBaseSerializer.Meta.extra_kwargs,
            "password": {"write_only": True, "required": True},
        }

    def validate_cpf(self, value):
        qs = UserProfile.objects.filter(cpf=value)
        if self.instance:
            qs = qs.exclude(user=self.instance)
        if qs.exists():
            raise serializers.ValidationError("Ja existe um usuario com este CPF.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        profile_data = validated_data.pop("profile", {})
        cpf_value = profile_data.get("cpf")

        # aqui você pode gerar username a partir do email, se quiser
        # por exemplo:
        # email = validated_data.get("email")
        # if email and not validated_data.get("username"):
        #     validated_data["username"] = email.split("@")[0]

        user = User.objects.create_user(password=password, **validated_data)
        UserProfile.objects.update_or_create(user=user, defaults={"cpf": cpf_value})
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        profile_data = validated_data.pop("profile", {})
        cpf_value = profile_data.get("cpf")

        user = super().update(instance, validated_data)
        if cpf_value is not None:
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"cpf": cpf_value},
            )

        if password is not None:
            user.set_password(password)
            user.save()
        return user


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = "__all__"


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer exclusivo para UPDATE/PATCH:
    ✅ Só permite editar first_name e last_name
    """

    class Meta:
        model = User
        fields = ("first_name", "last_name")
