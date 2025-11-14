# app_users/models.py (COMPLETO E CORRIGIDO)
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
# from .models import Profile <--- REMOVIDO PARA EVITAR IMPORTAÇÃO CIRCULAR

# Importações de imagem movidas para forms.py, pois são usadas apenas lá.
# from io import BytesIO
# from PIL import Image, ImageOps 
# from django import forms

User = get_user_model() # Obtém o modelo User nativo do Django.

# Removido ProfileInlineForm e lógica PIL, que foram para app_users/forms.py

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar_name = models.CharField(max_length=255, blank=True)
    avatar_content_type = models.CharField(max_length=100, blank=True)
    avatar_bytes = models.BinaryField(null=True, blank=True, editable=True)

    def has_avatar(self) -> bool:
        return bool(self.avatar_bytes)

    def __str__(self):
        return f"Perfil de {self.user.username}"

    # 🎯 PROPRIEDADE PARA O JAZZMIN (configurada para usar a rota 'users-avatar-me')
    @property
    def user_avatar(self) -> str:
        """
        Propriedade que o Jazzmin busca. Retorna a URL da API para o avatar.
        """
        try:
             # Usa a rota simples que não precisa do ID do usuário logado.
             return reverse("users-avatar-me") 
        except Exception:
             # Fallback
             return "/static/img/default_avatar.png"