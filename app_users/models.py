# app_users/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import admin 
from django.utils.html import format_html 

User = get_user_model() 


class Avatar(models.Model):
    # Relacionamento 1:1 com o User nativo
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="avatar") # related_name: "avatar"
    avatar_name = models.CharField(max_length=255, blank=True)
    avatar_content_type = models.CharField(max_length=100, blank=True)
    # Campo para armazenar o binário da imagem
    avatar_bytes = models.BinaryField(null=True, blank=True, editable=True)

    class Meta:
        # Garante o nome da tabela no DB.
        db_table = 'app_users_avatar' 

    def has_avatar(self) -> bool:
        return bool(self.avatar_bytes)

    def __str__(self):
        return f"Avatar de {self.user.username}"

    @property
    @admin.display(description="Prévia do Avatar")
    def user_avatar(self):
        try:
            if self.avatar_bytes:
                 avatar_url = reverse("users-avatar", args=[self.user_id])
                 return format_html(
                     '<img src="{}" width="100" height="100" style="border-radius: 5px;" />', 
                     avatar_url
                 )
            return "Nenhuma imagem"
        except Exception:
            return format_html('<img src="/static/img/default_avatar.png" width="100" height="100" style="border-radius: 5px;" />')