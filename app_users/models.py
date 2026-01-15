# app_users/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib import admin
from django.utils.html import format_html
from django.contrib.auth.models import Group
from simple_history.models import HistoricalRecords

User = get_user_model()

class UserProfile(models.Model):
    history = HistoricalRecords(excluded_fields=['avatar_bytes'])
    # Relacionamento 1:1. related_name="avatar" (crucial)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="avatar")
    cpf = models.CharField("CPF", max_length=11, blank=True, null=True, unique=True)

    # Telefone (obrigatório para integração Pagar.me)
    phone_country_code = models.CharField("Código do País", max_length=3, default="55")
    phone_area_code = models.CharField("DDD", max_length=3, default="")
    phone_number = models.CharField("Número do Telefone", max_length=15, default="")

    avatar_name = models.CharField(max_length=255, blank=True)
    avatar_content_type = models.CharField(max_length=100, blank=True)
    avatar_bytes = models.BinaryField(null=True, blank=True, editable=True)
    
   

    class Meta:
        db_table = 'app_user_custom'  # Nome da tabela no DB

    def has_avatar(self) -> bool:
        return bool(self.avatar_bytes)

    @property
    def home_phone(self) -> dict:
        """Retorna o telefone no formato esperado pela API Pagar.me."""
        return {
            "country_code": self.phone_country_code,
            "area_code": self.phone_area_code,
            "number": self.phone_number,
        }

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

# -------------------------------------------------------------------------
# Perfil adicional para os grupos do Django (sem tocar nas tabelas auth)
# -------------------------------------------------------------------------

class GroupProfile(models.Model):
    """
    Perfil estendido para o Group do Django.
    Mantém descrição livre e flag 'active' (True por padrão).
    Relacionamento OneToOne com auth.Group para não alterar tabelas do Django.
    """
    history = HistoricalRecords(excluded_fields=['avatar_bytes'])
    group = models.OneToOneField(Group, on_delete=models.CASCADE, related_name="profile")
    description = models.TextField("Descrição", blank=True, null=True)
    active = models.BooleanField("Ativo", default=True)

    class Meta:
        db_table = "app_group_custom"
        verbose_name = "Perfil de Grupo"
        verbose_name_plural = "Perfis de Grupo"

    def __str__(self):
        return f"Perfil do grupo: {self.group.name}"


# -------------------------------------------------------------------------
# Modelo de Endereço
# -------------------------------------------------------------------------

class Address(models.Model):
    """
    Endereço do usuário.
    Relacionamento 1:1 - cada usuário possui no máximo um endereço.
    """
    history = HistoricalRecords(excluded_fields=['avatar_bytes'])
    UF_CHOICES = [
        ('AC', 'Acre'), ('AL', 'Alagoas'), ('AP', 'Amapá'), ('AM', 'Amazonas'),
        ('BA', 'Bahia'), ('CE', 'Ceará'), ('DF', 'Distrito Federal'),
        ('ES', 'Espírito Santo'), ('GO', 'Goiás'), ('MA', 'Maranhão'),
        ('MT', 'Mato Grosso'), ('MS', 'Mato Grosso do Sul'), ('MG', 'Minas Gerais'),
        ('PA', 'Pará'), ('PB', 'Paraíba'), ('PR', 'Paraná'), ('PE', 'Pernambuco'),
        ('PI', 'Piauí'), ('RJ', 'Rio de Janeiro'), ('RN', 'Rio Grande do Norte'),
        ('RS', 'Rio Grande do Sul'), ('RO', 'Rondônia'), ('RR', 'Roraima'),
        ('SC', 'Santa Catarina'), ('SP', 'São Paulo'), ('SE', 'Sergipe'), ('TO', 'Tocantins'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="address")

    zip_code = models.CharField("CEP", max_length=8)
    street = models.CharField("Logradouro", max_length=255)
    number = models.CharField("Número", max_length=20)
    complement = models.CharField("Complemento", max_length=100, blank=True)
    neighborhood = models.CharField("Bairro", max_length=100)
    city = models.CharField("Cidade", max_length=100)
    state = models.CharField("UF", max_length=2, choices=UF_CHOICES)

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        db_table = "app_user_address"
        verbose_name = "Endereço"
        verbose_name_plural = "Endereços"

    def __str__(self):
        return f"{self.street}, {self.number} - {self.city}/{self.state}"
