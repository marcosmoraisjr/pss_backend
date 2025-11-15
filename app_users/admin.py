from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User, Group
from django.utils.html import format_html, escape
from django.urls import reverse

from .models import Avatar
from .forms import AvatarInlineForm

# =====================================================================
# DESREGISTRA O ADMIN PADRÃO DO GROUP
# =====================================================================
admin.site.unregister(Group)

# =====================================================================
# ADMIN CUSTOMIZADO PARA GRUPOS
# =====================================================================
class CustomGroupAdmin(admin.ModelAdmin):
    list_display = ('styled_id', 'name')
    ordering = ('id',)

    @admin.display(description="ID")
    def styled_id(self, obj):
        """
        Exibe o ID com largura fixa de 40px, centralizado.
        """
        return format_html(
            '<span style="display:inline-block; width:40px; text-align:center;">{}</span>',
            obj.id
        )

# =====================================================================
# REGISTRA O GROUP COM O ADMIN CUSTOMIZADO
# =====================================================================
admin.site.register(Group, CustomGroupAdmin)


# 1. Define o StackedInline para o modelo Avatar (A ABA DE FOTO)
class AvatarInline(admin.StackedInline):
    """ Define o formulário Inline para a aba 'Avatar' """
    model = Avatar 
    can_delete = False
    verbose_name_plural = 'Avatar' 
    fk_name = 'user'
    max_num = 1
    
    form = AvatarInlineForm
    
    # O campo de upload e a prévia de 100x100px (user_avatar)
    fields = (('avatar_upload', 'user_avatar'), 'avatar_name', 'avatar_content_type')
    readonly_fields = ('user_avatar', 'avatar_name', 'avatar_content_type')
    
    def has_add_permission(self, request, obj=None):
        return False
    
    # Garante que o objeto Avatar exista
    def get_formset(self, request, obj=None, **kwargs):
        if obj is not None:
            Avatar.objects.get_or_create(user=obj)
        return super().get_formset(request, obj, **kwargs)


# 2. Define o Admin customizado para o modelo User (CustomUserAdmin)
class CustomUserAdmin(UserAdmin):
    inlines = (AvatarInline,) 
    
    # Configuração das colunas para a LISTA de usuários
    list_display = (
        # 1ª Coluna: Avatar (32x32)
        # 2ª Coluna: nome dos campos
        # 3ª Coluna: conteudo dos campos
        'avatar_list_display', 
        'id',                  
        'username', 
        'email', 
        'first_name', 
        'last_name', 
        'is_staff'
    )
    
    # Adiciona 'id' e os métodos de preview a readonly_fields
    readonly_fields = UserAdmin.readonly_fields + ('id', 'avatar_preview_in_general', 'avatar_list_display')

    # MÉTODO: Exibe a imagem na lista (List View - 32x32)
    @admin.display(description="Avatar")
    def avatar_list_display(self, obj):
        """
        Retorna a prévia do avatar (real ou padrão) para a lista de usuários (32x32px).
        """
        try:
            avatar_obj = obj.avatar
        except Avatar.DoesNotExist:
            avatar_obj, created = Avatar.objects.get_or_create(user=obj)

        if avatar_obj and avatar_obj.avatar_bytes:
            url = reverse("users-avatar", args=[obj.id])
            
            return format_html(
                '<img src="{}" width="32" height="32" style="border-radius: 5px; object-fit: cover;" />', 
                escape(url)
            )
        else:
            return format_html(
                '<span style="display:inline-block; width:32px; height:32px; line-height:32px; text-align:center; font-size:16px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )

    # MÉTODO: Exibe o avatar na aba Geral (64x64)
    @admin.display(description="Avatar")
    def avatar_preview_in_general(self, obj):
        """
        Retorna a prévia do avatar (real ou padrão) para a aba Geral (64x64px).
        """
        if obj is None:
            return ""
        
        try:
            avatar_obj = obj.avatar
        except Avatar.DoesNotExist:
            avatar_obj, created = Avatar.objects.get_or_create(user=obj)

        if avatar_obj and avatar_obj.avatar_bytes:
            url = reverse("users-avatar", args=[obj.id])
            
            return format_html(
                '<img src="{}" width="64" height="64" style="border-radius: 5px;" />', 
                escape(url)
            )
        else:
            return format_html(
                '<span style="display:inline-block; width:64px; height:64px; line-height:64px; text-align:center; font-size:32px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )
            
    # CORREÇÃO DA ABA GERAL: Implementa o LAYOUT de 3 colunas e ID na aba Geral
    def get_fieldsets(self, request, obj=None):
        
        if obj:
            # Layout customizado para a tela de edição (apenas quando o objeto existe)
            fieldsets = (
                # 1. ABA GERAL: Organizada em 3 colunas no topo
                (None, { 
                    'fields': (
                        ('avatar_preview_in_general', 'id', 'username'), # <--- Layout em 3 colunas
                        'password', # Password sozinho na linha de baixo
                    ),
                }),
                
                # 2. Informações Pessoais (Padrão do UserAdmin)
                ('Informações Pessoais', {
                    'fields': ('first_name', 'last_name', 'email')
                }),
                
                # 3. Permissões (Padrão do UserAdmin)
                ('Permissões', {
                    'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
                }),
                
                # 4. Datas Importantes (Padrão do UserAdmin)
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