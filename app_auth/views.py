# app_auth/views.py

from rest_framework import generics, permissions
from app_users.serializers import UserSerializer # Importa o serializer de usuário

class RegisterView(generics.CreateAPIView):
    """
    POST /auth/register/
    Permite o cadastro de um novo usuário.
    Utiliza o UserSerializer e a permissão é AllowAny (qualquer um pode se registrar).
    """
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]