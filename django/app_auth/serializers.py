from datetime import datetime, timezone

from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from app_core.errors.http_error import httpError

UserModel = get_user_model()

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = UserModel.EMAIL_FIELD

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            email=email,
            password=password
        )

        if user is None:
            raise httpError.unauthorized("Credenciais inválidas")

        if not user.is_active:
            raise httpError.forbidden("Conta desativada")

        if hasattr(user, "email_verified") and not user.email_verified:
            raise httpError.forbidden("E-mail não verificado")

        data = super().validate(attrs)

        raw_access = data["access"]
        raw_refresh = data["refresh"]

        access_token = AccessToken(raw_access)
        refresh_token = RefreshToken(raw_refresh)

        access_exp = datetime.fromtimestamp(
            access_token["exp"], tz=timezone.utc
        ).isoformat()

        refresh_exp = datetime.fromtimestamp(
            refresh_token["exp"], tz=timezone.utc
        ).isoformat()

        return {
            "access_token": str(raw_access),
            "refresh_token": str(raw_refresh),
            "access_token_expires_at": access_exp,
            "refresh_token_expires_at": refresh_exp,
        }


class TokenObtainPairRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
       
class TokenObtainPairResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    access_token_expires_at = serializers.DateTimeField()
    refresh_token_expires_at = serializers.DateTimeField()


class TokenRefreshResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField(required=False)  


class TokenVerifyResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class LogoutResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


User = get_user_model()


class UserMeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "name", "cpf", "email", "phone", "created_at", "updated_at")


class SessionSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    access_token_expires_at = serializers.DateTimeField()
    refresh_token_expires_at = serializers.DateTimeField()


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "name", "cpf", "email", "phone", "password")
        extra_kwargs = {
            "password": {"write_only": True, "required": True},
            "name": {"required": True},
            "cpf": {"required": True},
            "phone": {"required": True},
            "email": {"required": True},
        }

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        return user


class RegisterResponseSerializer(serializers.Serializer):
    user = UserMeSerializer()
    session = SessionSerializer()
