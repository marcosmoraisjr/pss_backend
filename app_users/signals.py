# app_users/signals.py
"""
signals.py serve para ouvir eventos (signals) do Django, por exemplo post_save de User e Group, e executar 
código quando esses eventos ocorrem (no caso: criar avatar automático e — antes — criar GroupProfile).
"""
import uuid
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Avatar, GroupProfile

User = get_user_model()

# 1. CRIAÇÃO: Cria o Avatar SOMENTE quando o User é criado
@receiver(post_save, sender=User)
def create_user_avatar(sender, instance, created, **kwargs):
    """Cria um objeto Avatar para um User recém-criado, se ainda não existir."""
    if created:
        # Garante que ele só crie se o objeto 'avatar' (related_name) não existir
        if not hasattr(instance, 'avatar') or instance.avatar is None:
            placeholder_cpf = getattr(instance, "cpf", None) or uuid.uuid4().hex[:11]
            Avatar.objects.create(user=instance, cpf=placeholder_cpf)

# A função create_group_profile FOI REMOVIDA para resolver o IntegrityError,
# pois sua funcionalidade de criação agora é de responsabilidade do GroupProfileInline em admin.py.
