# app_users/signals.py (CORRIGIDO E SIMPLIFICADO)
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Avatar # 🚨 CORREÇÃO: Importa Avatar

User = get_user_model()

# 1. CRIAÇÃO: Cria o Avatar SOMENTE quando o User é criado
@receiver(post_save, sender=User)
def create_user_avatar(sender, instance, created, **kwargs):
    """Cria um objeto Avatar para um User recém-criado, se ainda não existir."""
    if created:
        # Garante que ele só crie se o objeto 'avatar' (related_name) não existir
        if not hasattr(instance, 'avatar') or instance.avatar is None:
            Avatar.objects.create(user=instance)
