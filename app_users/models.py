# app_users/models.py (COMPLETO E CORRIGIDO)
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import admin 
from django.utils.html import format_html 
from django.db.models.base import Model as Model 

User = get_user_model() 

# 🚨 CORREÇÃO: O ÚNICO modelo para dados do usuário.
class Avatar(models.Model):
    # Relacionamento 1:1. related_name="avatar" (crucial)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="avatar")
    avatar_name = models.CharField(max_length=255, blank=True)
    avatar_content_type = models.CharField(max_length=100, blank=True)
    # Campo para armazenar o binário da imagem
    avatar_bytes = models.BinaryField(null=True, blank=True, editable=True)

    class Meta:
        db_table = 'app_users_avatar' # Nome da tabela no DB

    def has_avatar(self) -> bool:
        return bool(self.avatar_bytes)

    def __str__(self):
        return f"Avatar de {self.user.username}"

    # 🎯 PROPRIEDADE CRÍTICA PARA PRÉ-VISUALIZAÇÃO NO ADMIN
    @property
    @admin.display(description="Prévia do Avatar")
    def user_avatar(self):
        try:
            # Garante que o objeto self.user exista e tenha o id
            if self.avatar_bytes and self.user_id: 
                 # Usa a rota por ID que você definiu em app_users/urls.py
                 avatar_url = reverse("users-avatar", args=[self.user_id])
                 # Retorna o HTML para exibir a miniatura
                 return format_html(
                     '<img src="{}" width="100" height="100" style="border-radius: 5px;" />', 
                     avatar_url
                 )
            
            return "Nenhuma imagem"
            
        except Exception:
            # Fallback
            return format_html('<img src="/static/img/default_avatar.png" width="100" height="100" style="border-radius: 5px;" />')