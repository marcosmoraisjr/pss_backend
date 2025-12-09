from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib import admin
from django.utils.html import format_html

User = get_user_model()


class Avatar(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="avatar",
    )

    cpf = models.CharField(
        max_length=11,
        unique=True,
        null=False,
        blank=False,
        verbose_name="CPF",
    )

    avatar = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="Avatar (path da imagem)",
    )

    class Meta:
        db_table = "app_user_custom" 

    def __str__(self):
        return f"Perfil de {self.user.username}"

    @property
    @admin.display(description="Prévia do Avatar")
    def user_avatar(self):
        """
        Usado no admin inline: mostra preview 100x100.
        """
        default_html = format_html(
            '<img src="/static/img/avatar_default.png" width="100" height="100" '
            'style="border-radius: 5px; object-fit: cover;" />'
        )

        if self.avatar:
            return format_html(
                '<img src="{}" width="100" height="100" '
                'style="border-radius: 5px; object-fit: cover;" />',
                self.avatar,
            )

        return default_html


# -------------------------------------------------------------------------
# Perfil adicional para os grupos do Django (sem tocar nas tabelas auth)
# -------------------------------------------------------------------------
class GroupProfile(models.Model):
    """
    Perfil estendido para o Group do Django.
    Mantém descrição livre e flag 'active' (True por padrão).
    Relacionamento OneToOne com auth.Group para não alterar tabelas do Django.
    """
    group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    description = models.TextField("Descrição", blank=True, null=True)
    active = models.BooleanField("Ativo", default=True)

    class Meta:
        db_table = "app_group_custom"
        verbose_name = "Perfil de Grupo"
        verbose_name_plural = "Perfis de Grupo"

    def __str__(self):
        return f"Perfil do grupo: {self.group.name}"
