from datetime import datetime
from typing import Any, Dict

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import exceptions, serializers
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken

from app_users.serializers import UserResponseSerializer

User = get_user_model()


def build_auth_session_from_refresh(refresh: RefreshToken) -> Dict[str, Any]:
    access = refresh.access_token

    access_exp = datetime.fromtimestamp(access["exp"], tz=timezone.utc)
    refresh_exp = datetime.fromtimestamp(refresh["exp"], tz=timezone.utc)

    return {
        "access": str(access),
        "refresh": str(refresh),
        "access_expires_at": access_exp.isoformat(),
        "refresh_expires_at": refresh_exp.isoformat(),
    }


def build_auth_session_for_user(user: User) -> Dict[str, Any]: # type: ignore
    refresh = RefreshToken.for_user(user)
    return build_auth_session_from_refresh(refresh)


class TokenPairResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    access_expires_at = serializers.DateTimeField()
    refresh_expires_at = serializers.DateTimeField()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    email_field = User.EMAIL_FIELD

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.email_field] = serializers.EmailField(write_only=True)
        self.fields.pop(self.username_field, None)

    def validate(self, attrs):
        email = attrs.get(self.email_field)

        try:
            user = User.objects.get(**{f"{self.email_field}__iexact": email})
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            raise exceptions.AuthenticationFailed(
                self.error_messages["no_active_account"],
                "no_active_account",
            )

        attrs[self.username_field] = getattr(user, self.username_field)
        data = super().validate(attrs)

        refresh = RefreshToken(data["refresh"])
        return build_auth_session_from_refresh(refresh)


class CustomTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        refresh = RefreshToken(attrs["refresh"])
        access = refresh.access_token

        access_exp = datetime.fromtimestamp(access["exp"], tz=timezone.utc)
        refresh_exp = datetime.fromtimestamp(refresh["exp"], tz=timezone.utc)

        data["access_expires_at"] = access_exp.isoformat()
        data["refresh_expires_at"] = refresh_exp.isoformat()

        return data


class AuthSessionSerializer(TokenPairResponseSerializer):
    user = UserResponseSerializer()
