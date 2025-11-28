
import re

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import UserProfile

User = get_user_model()


class UserResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    email = serializers.EmailField(allow_blank=True)
    first_name = serializers.CharField(allow_blank=True)
    last_name = serializers.CharField(allow_blank=True)
    cpf = serializers.CharField(source="profile.cpf")
    is_staff = serializers.BooleanField()
    is_active = serializers.BooleanField()

    class Meta:
        ref_name = "User"

    def to_representation(self, instance):
        # Guarantee profile exists so CPF is always present in the payload
        profile = getattr(instance, "profile", None)
        if profile is None:
            profile, _ = UserProfile.objects.get_or_create(user=instance)
            setattr(instance, "profile", profile)
        return super().to_representation(instance)


class UserWriteSerializer(serializers.ModelSerializer):
    cpf = serializers.CharField(required=True)

    class Meta:
        model = User
        ref_name = "UserWrite"
        fields = (
            "username",
            "email",
            "first_name",
            "last_name",
            "cpf",
            "password",
        )
        extra_kwargs = {
            "password": {"write_only": True, "required": True},
        }

    def validate_cpf(self, value: str) -> str:
        digits = re.sub(r"\D", "", value or "")
        if len(digits) != 11:
            raise serializers.ValidationError("O CPF precisa ter exatamente 11 dígitos.")

        qs = UserProfile.objects.filter(cpf=digits)
        if self.instance:
            qs = qs.exclude(user=self.instance)
        if qs.exists():
            raise serializers.ValidationError("Este CPF já está em uso")
        return digits

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        cpf = validated_data.pop("cpf")
        user = User.objects.create_user(password=password, **validated_data)
        UserProfile.objects.create(user=user, cpf=cpf)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        cpf = validated_data.pop("cpf", None)
        user = super().update(instance, validated_data)
        if password is not None:
            user.set_password(password)
            user.save()
        if cpf is not None:
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.cpf = cpf
            profile.save()
        return user


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = "__all__"
