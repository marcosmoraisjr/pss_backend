# app_users/signals.py (COMPLETO E CORRIGIDO)
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
# from ..app_core.models import Profile  <--- REMOVIDO
from .models import Profile # <--- IMPORTA AGORA DO NOVO LOCAL

@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def ensure_profile(sender, instance, **kwargs):
    Profile.objects.get_or_create(user=instance)