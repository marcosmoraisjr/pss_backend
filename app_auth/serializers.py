from django.contrib.auth import get_user_model
from django.utils.text import slugify
from rest_framework import serializers

from datetime import datetime, timezone as dt_timezone
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework.exceptions import ValidationError

from app_users.serializers import UserSerializer  # já existe
from app_users.models import UserProfile

User = get_user_model()


class AccessTokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    access_expires_at = serializers.DateTimeField()


class CustomTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField(
        write_only=True,
        required=True,
        allow_blank=False,
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
        trim_whitespace=False,
    )

    access = serializers.CharField(read_only=True)
    access_expires_at = serializers.DateTimeField(read_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        if not email:
            raise ValidationError({"email": ["Este campo é obrigatório."]})
        if not password:
            raise ValidationError({"password": ["Este campo é obrigatório."]})

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise ValidationError(
                {"non_field_errors": ["Credenciais inválidas."]}
            )

        if not user.check_password(password):
            raise ValidationError(
                {"non_field_errors": ["Credenciais inválidas."]}
            )

        if not user.is_active:
            raise ValidationError(
                {"non_field_errors": ["Usuário inativo."]}
            )

        access_token = AccessToken.for_user(user)
        access_exp = datetime.fromtimestamp(access_token["exp"], tz=dt_timezone.utc)

        return {
            "access": str(access_token),
            "access_expires_at": access_exp.isoformat(),
        }


class AuthSessionSerializer(AccessTokenResponseSerializer):
    user = UserSerializer()


class RegisterUserSerializer(serializers.ModelSerializer):
    # password obrigatório, write_only
    password = serializers.CharField(
        write_only=True,
        min_length=1,
        max_length=128,
        style={"input_type": "password"},
    )
    cpf = serializers.CharField(
        required=True,
        allow_blank=False,
    )

    class Meta:
        model = User
        # NÃO expomos username aqui
        fields = ("email", "first_name", "last_name", "password", "cpf")
        extra_kwargs = {
            "email": {"required": True, "allow_blank": False},
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
        }

    def validate_cpf(self, value: str) -> str:
        if UserProfile.objects.filter(cpf=value).exists():
            raise serializers.ValidationError("Ja existe um usuario com este CPF.")
        return value

    def validate_email(self, value: str) -> str:
        # se quiser garantir unicidade de email
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Já existe um usuário com este e-mail.")
        return value

    def _generate_username(self, email: str) -> str:
        """
        Gera um username "inteligente" baseado no e-mail e garante unicidade.
        Ex.: "joao.silva@gmail.com" -> "joao-silva", "joao-silva-1", "joao-silva-2", ...
        """
        local_part = email.split("@", 1)[0]
        base = slugify(local_part) or "user"
        base = base[:150]  # limite padrão do Django

        username = base
        idx = 1
        while User.objects.filter(username=username).exists():
            suffix = f"-{idx}"
            # garante que não ultrapasse 150 chars
            max_base_len = 150 - len(suffix)
            username = f"{base[:max_base_len]}{suffix}"
            idx += 1

        return username

    def create(self, validated_data):
        password = validated_data.pop("password")
        cpf = validated_data.pop("cpf")
        email = validated_data["email"]

        username = self._generate_username(email)

        user = User(
            username=username,
            email=email,
            first_name=validated_data["first_name"],
            last_name=validated_data["last_name"],
        )
        user.set_password(password)
        user.save()
        UserProfile.objects.create(user=user, cpf=cpf)
        return user
