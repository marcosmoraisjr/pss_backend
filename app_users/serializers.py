# app_users/serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Avatar  # app_user_custom

User = get_user_model()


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

    def to_representation(self, instance):
        cpf_value = None
        if hasattr(instance, 'avatar') and instance.avatar:
            cpf_value = instance.avatar.cpf

        return {
            "id": instance.id,
            "username": instance.username,
            "email": instance.email,
            "first_name": instance.first_name or "",
            "last_name": instance.last_name or "",
            "is_staff": instance.is_staff,
            "is_active": instance.is_active,
            "cpf": cpf_value,
        }


class UserSerializer(serializers.ModelSerializer):
    cpf = serializers.CharField(write_only=True, required=False, allow_null=True, allow_blank=True)
    cpf_out = serializers.CharField(source="avatar.cpf", read_only=True)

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
            "cpf",       # usada no POST/PUT/PATCH
            "cpf_out",   # aparece nas respostas GET
        )
        extra_kwargs = {
            "password": {"write_only": True, "required": True},
            "id": {"read_only": True},
            "is_staff": {"read_only": True},
            "is_active": {"read_only": True},
        }

    def create(self, validated_data):
        cpf = validated_data.pop("cpf", None)
        password = validated_data.pop("password")

        # cria usuário
        user = User.objects.create_user(password=password, **validated_data)

        # cria Avatar com CPF (se fornecido)
        Avatar.objects.create(user=user, cpf=cpf or "")

        return user

    def update(self, instance, validated_data):
        cpf = validated_data.pop("cpf", None)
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
            avatar.save()

        return user


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = "__all__"
