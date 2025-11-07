# app_core/models.py
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar_name = models.CharField(max_length=255, blank=True)
    avatar_content_type = models.CharField(max_length=100, blank=True)
    avatar_bytes = models.BinaryField(null=True, blank=True, editable=True)

    def has_avatar(self) -> bool:
        return bool(self.avatar_bytes)

    def __str__(self):
        return f"Perfil de {self.user.username}"
    
    @property
    def avatar_admin(self) -> str:
        """URL da imagem para o Jazzmin (vazia se não tiver avatar)."""
        return reverse("core-avatar", args=[self.user_id]) if self.avatar_bytes else ""
