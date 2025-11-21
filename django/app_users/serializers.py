# app_users/serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

# Obtém o modelo de Usuário atualmente ativo no projeto (nativo do Django)
User = get_user_model()

# Serializer para o modelo de Usuário
class UserSerializer(serializers.ModelSerializer):
    """
    Serializa o modelo de Usuário nativo do Django.
    Usado para converter dados do modelo em JSON (leitura) e JSON em dados do modelo (escrita).
    """
    class Meta:
        model = User
        # Os campos que você quer que sejam lidos/escritos pela API.
        fields = ('id', 'name', 'cpf', 'email', 'phone', 'is_staff', 'is_active', 'password', 'created_at', 'updated_at')
        
        # Configurações adicionais para os campos
        extra_kwargs = {
            # Faz com que a senha seja OBRIGATÓRIA na criação, mas não visível na leitura (write_only=True)
            'password': {'write_only': True, 'required': True},
            # Torna o ID apenas para leitura (não pode ser alterado via API)
            'id': {'read_only': True},
            # Torna is_staff e is_active apenas para leitura, se o usuário for não-administrador
            'is_staff': {'read_only': True}, 
            'is_active': {'read_only': True}, 
            'created_at': {'read_only': True},
            'updated_at': {'read_only': True},
            'name': {'required': True},
            'cpf': {'required': True},
            'phone': {'required': True},
        }

    def create(self, validated_data):
        """
        Sobrescreve o método de criação para garantir que a senha seja hasheada.
        """
        password = validated_data.pop('password', None)
        user = User.objects.create(**validated_data)
        if password is not None:
            user.set_password(password) # set_password faz o hash da senha
            user.save()
        return user

    def update(self, instance, validated_data):
        """
        Sobrescreve o método de atualização para garantir que a senha seja hasheada se for alterada.
        """
        password = validated_data.pop('password', None)
        user = super().update(instance, validated_data)
        if password is not None:
            user.set_password(password)
            user.save()
        return user

# Serializer para o modelo de Grupo do Django (usado no GroupViewSet)
class GroupSerializer(serializers.ModelSerializer):
    """
    Serializa o modelo de Grupo nativo do Django.
    """
    class Meta:
        model = Group
        fields = '__all__'
