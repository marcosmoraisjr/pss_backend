from rest_framework import serializers
import logging
from django.contrib.auth import get_user_model

from app_users.serializers import UserResponseSerializer

logger = logging.getLogger(__name__)

User = get_user_model()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class LoginResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField(required=True)
    access_token_expires_at = serializers.DateTimeField(required=True)
    user = UserResponseSerializer(required=True)
