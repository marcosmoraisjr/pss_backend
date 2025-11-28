# app_users/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import admin
from django.utils.html import format_html
from django.core.validators import RegexValidator

User = get_user_model()

# O ÚNICO modelo para dados do usuário.
class Avatar(models.Model):
    # Relacionamento 1:1. related_name="avatar" (crucial)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="avatar")
    avatar_name = models.CharField(max_length=255, blank=True)
    avatar_content_type = models.CharField(max_length=100, blank=True)
    # Campo para armazenar o binário da imagem
    avatar_bytes = models.BinaryField(null=True, blank=True, editable=True)

    class Meta:
        db_table = 'app_user_custom'  # Nome da tabela no DB

    def has_avatar(self) -> bool:
        return bool(self.avatar_bytes)

    def __str__(self):
        return f"Avatar de {self.user.username}"

    # 🎯 PROPRIEDADE CRÍTICA PARA PRÉ-VISUALIZAÇÃO NO ADMIN
    @property
    @admin.display(description="Prévia do Avatar")
    def user_avatar(self):
        # Fallback padrão com caminho estático correto
        default_html = format_html(
             '<img src="/static/img/avatar_default.png" width="100" height="100" style="border-radius: 5px; object-fit: cover;" />'
        )

        try:
            # 1. Tenta usar a rota da API (users-avatar) se houver avatar no banco
            if self.avatar_bytes and self.user_id:
                 # ⚠️ CORREÇÃO: Adicionar o namespace 'app_users:'
                 avatar_url = reverse("app_users:users-avatar", args=[self.user_id]) 
                 return format_html(
                     '<img src="{}" width="100" height="100" style="border-radius: 5px; object-fit: cover;" />',
                     avatar_url
                 )

            # 2. Se não tem bytes, retorna o fallback estático
            return default_html

        except Exception:
            # 3. Em caso de erro na resolução de URL, retorna o fallback estático
            return default_html

cpf_validator = RegexValidator(
    regex=r"^\d{11}$", message="CPF must have exactly 11 digits (numbers only)."
)


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    cpf = models.CharField("CPF", max_length=11, unique=True, validators=[cpf_validator])

    class Meta:
        db_table = "app_user_profile"
        verbose_name = "Perfil de Usuário"
        verbose_name_plural = "Perfis de Usuários"

    def __str__(self):
        return f"Perfil de {self.user.username}"

# -------------------------------------------------------------------------
# Perfil adicional para os grupos do Django (sem tocar nas tabelas auth)
# -------------------------------------------------------------------------
from django.contrib.auth.models import Group

class GroupProfile(models.Model):
    """
    Perfil estendido para o Group do Django.
    Mantém descrição livre e flag 'active' (True por padrão).
    Relacionamento OneToOne com auth.Group para não alterar tabelas do Django.
    """
    group = models.OneToOneField(Group, on_delete=models.CASCADE, related_name="profile")
    description = models.TextField("Descrição", blank=True, null=True)
    active = models.BooleanField("Ativo", default=True)

    class Meta:
        db_table = "app_group_custom"
        verbose_name = "Perfil de Grupo"
        verbose_name_plural = "Perfis de Grupo"

    def __str__(self):
        return f"Perfil do grupo: {self.group.name}"
