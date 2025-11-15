# app_users/admin.py (CÓDIGO COMPLETO E CORRIGIDO)
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html, escape
from django.urls import reverse
from .models import Avatar 
from .forms import AvatarInlineForm 


# 1. Define o StackedInline para o modelo Avatar (A ABA DE FOTO)
class AvatarInline(admin.StackedInline):
    """ Define o formulário Inline para a aba 'Avatar' """
    model = Avatar 
    can_delete = False
    verbose_name_plural = 'Avatar' 
    fk_name = 'user'
    max_num = 1
    
    form = AvatarInlineForm
    
    # Usa a property 'user_avatar' definida em models.py para exibir a imagem
    fields = (('avatar_upload', 'user_avatar'), 'avatar_name', 'avatar_content_type')
    # Todos os campos de metadados e prévia são somente leitura
    readonly_fields = ('user_avatar', 'avatar_name', 'avatar_content_type')
    
    def has_add_permission(self, request, obj=None):
        return False
    
    # Garante que o objeto Avatar exista (para evitar a perda da aba)
    def get_formset(self, request, obj=None, **kwargs):
        if obj is not None:
            Avatar.objects.get_or_create(user=obj)
        return super().get_formset(request, obj, **kwargs)


# 2. Define o Admin customizado para o modelo User (CustomUserAdmin)
class CustomUserAdmin(UserAdmin):
    # Mantém a inline para que o upload e a aba separada funcionem
    inlines = (AvatarInline,) 
    
    # 🚨 CORREÇÃO DO FieldError: Mover a função para DENTRO da classe
    @admin.display(description="Avatar")
    def avatar_preview_in_general(self, obj):
        """
        Retorna a prévia do avatar (real ou padrão) no formato 64x64px.
        """
        if obj is None:
            return "" # Não mostra na tela de criação
        
        try:
            # Tenta obter o objeto Avatar
            avatar_obj = obj.avatar
        except Avatar.DoesNotExist:
            # Cria se não existir e continua
            avatar_obj, created = Avatar.objects.get_or_create(user=obj)

        if avatar_obj and avatar_obj.avatar_bytes:
            # Se o avatar existe, usa a URL definida na view
            url = reverse("users-avatar", args=[obj.id])
            
            return format_html(
                '<img src="{}" width="64" height="64" style="border-radius: 5px;" />', 
                escape(url)
            )
        else:
            # Se não existe, usa o ícone padrão (64x64px)
            return format_html(
                '<span style="display:inline-block; width:64px; height:64px; line-height:64px; text-align:center; font-size:32px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )
            
    # Adiciona 'id' e o novo método de preview a readonly_fields
    readonly_fields = UserAdmin.readonly_fields + ('id', 'avatar_preview_in_general')


    # 🚨 IMPLEMENTAÇÃO DO LAYOUT DE 3 COLUNAS E DO ID
    def get_fieldsets(self, request, obj=None):
        
        if obj:
            # Reescrevemos os fieldsets para obter o controle total e o layout de 3 colunas
            fieldsets = (
                ('Geral', {
                    'fields': (
                        # 1ª Linha: Coluna 1 (Avatar), Coluna 2 (ID), Coluna 3 (Username)
                        ('avatar_preview_in_general', 'id', 'username'), 
                        # 2ª Linha (abaixo de Coluna 2 e 3): Senha
                        ('password',),
                    ),
                }),
                ('Informações Pessoais', {
                    'fields': ('first_name', 'last_name', 'email')
                }),
                ('Permissões', {
                    # Mantém os campos de permissão originais
                    'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
                }),
                ('Datas Importantes', {
                    'fields': ('last_login', 'date_joined'),
                }),
            )
        else:
            # Usa o fieldset padrão do UserAdmin para a tela de criação
            fieldsets = super().get_fieldsets(request, obj)
            
        return fieldsets

    # Garante que inlines só apareçam na tela de edição (objeto já existente)
    def get_formsets_with_inlines(self, request, obj=None):
        if obj is None:
            return []
        return super().get_formsets_with_inlines(request, obj)


# 3. REGISTRO
if User in admin.site._registry:
    del admin.site._registry[User]
    
admin.site.register(User, CustomUserAdmin)