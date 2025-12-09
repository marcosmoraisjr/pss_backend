import re
from datetime import datetime, timezone as dt_timezone

from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.tokens import AccessToken

from app_users.models import Avatar
from app_users.serializers import UserResponseSerializer

User = get_user_model()


class AccessTokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    access_expires_at = serializers.DateTimeField()
    user = UserResponseSerializer()


class EmailLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    access = serializers.CharField(read_only=True)
    access_expires_at = serializers.CharField(read_only=True)
    user = UserResponseSerializer(read_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        user = User.objects.filter(email__iexact=email).first()

        if user is None or not user.check_password(password):
            raise serializers.ValidationError(
                {"detail": "Credenciais inv\u00e1lidas."}, code="authorization"
            )

        if not user.is_active:
            raise serializers.ValidationError(
                {"detail": "Usu\u00e1rio inativo."}, code="authorization"
            )

        access = AccessToken.for_user(user)
        access_exp = datetime.fromtimestamp(access["exp"], tz=dt_timezone.utc)

        return {
            "access": str(access),
            "access_expires_at": access_exp.isoformat(),
            "user": UserResponseSerializer(user).data,
        }


class AuthSessionSerializer(AccessTokenResponseSerializer):
    pass


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    cpf = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("E-mail já cadastrado.")
        return value

    def validate_cpf(self, value: str) -> str:
        if Avatar.objects.filter(cpf=value).exists():
            raise serializers.ValidationError("CPF já cadastrado.")
        return value

    def _generate_username(self, email: str) -> str:
        base = email.split("@")[0]
        base = re.sub(r"[^\w.@+-]", "", base) or "user"
        base = base[:150]
        candidate = base
        suffix = 1
        while User.objects.filter(username=candidate).exists():
            candidate = f"{base}{suffix}"
            candidate = candidate[:150]
            suffix += 1
        return candidate

    def create(self, validated_data):
        email = validated_data["email"]
        username = self._generate_username(email)

        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
            password=validated_data["password"],
        )

        avatar, _ = Avatar.objects.get_or_create(user=user)
        avatar.cpf = validated_data["cpf"]
        avatar.save()

        return user
