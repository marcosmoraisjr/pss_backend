from rest_framework import serializers

from datetime import datetime
from django.utils import timezone
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from app_users.serializers import UserSerializer


class TokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    access_expires_at = serializers.DateTimeField()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        refresh = RefreshToken(data["refresh"])
        access = refresh.access_token

        access_exp = datetime.fromtimestamp(access["exp"], tz=timezone.utc)

        # Retorna apenas o access token, sem o refresh
        return {
            "access": str(access),
            "access_expires_at": access_exp.isoformat(),
        }


class AuthSessionSerializer(TokenResponseSerializer):
    user = UserSerializer()
