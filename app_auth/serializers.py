from rest_framework import serializers

from datetime import datetime
from django.utils import timezone
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from app_users.serializers import UserSerializer

class TokenPairResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    access_expires_at = serializers.DateTimeField()
    refresh_expires_at = serializers.DateTimeField()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        refresh = RefreshToken(data["refresh"])
        access = refresh.access_token

        access_exp = datetime.fromtimestamp(access["exp"], tz=timezone.utc)
        refresh_exp = datetime.fromtimestamp(refresh["exp"], tz=timezone.utc)

        data["access_expires_at"] = access_exp.isoformat()
        data["refresh_expires_at"] = refresh_exp.isoformat()

        return data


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
    user = UserSerializer()
