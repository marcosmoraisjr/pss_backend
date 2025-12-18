# app_users/serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import UserProfile, Address

User = get_user_model()


class AddressSerializer(serializers.ModelSerializer):
    """Serializer para o modelo Address."""

    class Meta:
        model = Address
        fields = (
            "id",
            "zip_code",
            "street",
            "number",
            "complement",
            "neighborhood",
            "city",
            "state",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class PhoneSerializer(serializers.Serializer):
    """Serializer para telefone no formato Pagar.me."""
    country_code = serializers.CharField(required=True)
    area_code = serializers.CharField(required=True)
    number = serializers.CharField(required=True)


class UserResponseSerializer(serializers.Serializer):
    """
    Serializer de resposta para User com todos os campos obrigatórios.
    Usado para tipagem correta no heyapi/openapi.
    """
    id = serializers.IntegerField(required=True)
    username = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    first_name = serializers.CharField(required=True, allow_blank=True)
    last_name = serializers.CharField(required=True, allow_blank=True)
    is_staff = serializers.BooleanField(required=True)
    is_active = serializers.BooleanField(required=True)
    cpf = serializers.CharField(required=True, allow_null=True, allow_blank=True)
    phone = PhoneSerializer(required=False, allow_null=True)
    address = AddressSerializer(required=False, allow_null=True)

    def to_representation(self, instance):
        cpf_value = None
        phone_data = None
        if hasattr(instance, 'avatar') and instance.avatar:
            cpf_value = instance.avatar.cpf
            if instance.avatar.phone_area_code and instance.avatar.phone_number:
                phone_data = instance.avatar.home_phone

        address_data = None
        if hasattr(instance, 'address'):
            try:
                address_data = AddressSerializer(instance.address).data
            except Address.DoesNotExist:
                address_data = None

        return {
            "id": instance.id,
            "username": instance.username,
            "email": instance.email,
            "first_name": instance.first_name or "",
            "last_name": instance.last_name or "",
            "is_staff": instance.is_staff,
            "is_active": instance.is_active,
            "cpf": cpf_value,
            "phone": phone_data,
            "address": address_data,
        }


class UserSerializer(serializers.ModelSerializer):
    cpf = serializers.CharField(write_only=True, required=False, allow_null=True, allow_blank=True)
    cpf_out = serializers.CharField(source="avatar.cpf", read_only=True)

    # Telefone (write) - obrigatório para integração Pagar.me
    phone_country_code = serializers.CharField(write_only=True, required=False, default="55")
    phone_area_code = serializers.CharField(write_only=True, required=True, min_length=2, max_length=3)
    phone_number = serializers.CharField(write_only=True, required=True, min_length=8, max_length=9)

    # Telefone (read)
    phone = PhoneSerializer(source="avatar.home_phone", read_only=True)

    address = AddressSerializer(read_only=True, allow_null=True)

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
            "password",
            "cpf",               # usada no POST/PUT/PATCH
            "cpf_out",           # aparece nas respostas GET
            "phone_country_code",  # write
            "phone_area_code",     # write
            "phone_number",        # write
            "phone",             # read (objeto completo)
            "address",           # endereço do usuário (read-only aqui)
        )
        extra_kwargs = {
            "password": {"write_only": True, "required": True},
            "id": {"read_only": True},
            "is_staff": {"read_only": True},
            "is_active": {"read_only": True},
        }

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        # Garante que address seja null se não existir
        if not hasattr(instance, 'address'):
            ret['address'] = None
        else:
            try:
                _ = instance.address
            except Address.DoesNotExist:
                ret['address'] = None

        # Garante que phone seja null se não tiver dados
        if hasattr(instance, 'avatar') and instance.avatar:
            if not instance.avatar.phone_area_code or not instance.avatar.phone_number:
                ret['phone'] = None
        else:
            ret['phone'] = None

        return ret

    def create(self, validated_data):
        cpf = validated_data.pop("cpf", None)
        phone_country_code = validated_data.pop("phone_country_code", "55")
        phone_area_code = validated_data.pop("phone_area_code", "")
        phone_number = validated_data.pop("phone_number", "")
        password = validated_data.pop("password")

        # cria usuário
        user = User.objects.create_user(password=password, **validated_data)

        # cria Avatar com CPF e telefone
        Avatar.objects.create(
            user=user,
            cpf=cpf or "",
            phone_country_code=phone_country_code,
            phone_area_code=phone_area_code,
            phone_number=phone_number,
        )

        return user

    def update(self, instance, validated_data):
        cpf = validated_data.pop("cpf", None)
        phone_country_code = validated_data.pop("phone_country_code", None)
        phone_area_code = validated_data.pop("phone_area_code", None)
        phone_number = validated_data.pop("phone_number", None)
        password = validated_data.pop("password", None)

        # atualiza campos do User
        user = super().update(instance, validated_data)

        # atualiza senha
        if password:
            user.set_password(password)
            user.save()

        # garante existência do Avatar
        avatar, created = Avatar.objects.get_or_create(user=user)

        # atualiza cpf se enviado
        if cpf is not None:
            avatar.cpf = cpf

        # atualiza telefone se enviado
        if phone_country_code is not None:
            avatar.phone_country_code = phone_country_code
        if phone_area_code is not None:
            avatar.phone_area_code = phone_area_code
        if phone_number is not None:
            avatar.phone_number = phone_number

        avatar.save()

        return user


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = "__all__"
