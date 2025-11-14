# app_users/signals.py 
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Avatar # 🚨 MUDANÇA: Importa Avatar

User = get_user_model()

# 1. CRIAÇÃO: Cria o Avatar SOMENTE quando o User é criado
@receiver(post_save, sender=User)
def create_user_avatar(sender, instance, created, **kwargs):
    """Cria um objeto Avatar para um User recém-criado."""
    if created:
        Avatar.objects.create(user=instance) # 🚨 MUDANÇA: Cria Avatar

# 2. SALVAMENTO: Garante que o Avatar seja salvo quando o User é salvo
@receiver(post_save, sender=User)
def save_user_avatar(sender, instance, **kwargs):
    """Salva o Avatar associado sempre que o User é salvo (para updates)."""
    # 🚨 CORREÇÃO: Usa o related_name 'avatar' e o salva.
    if hasattr(instance, 'avatar'): 
        instance.avatar.save()