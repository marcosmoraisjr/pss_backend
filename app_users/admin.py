# app_users/admin.py
from django.contrib import admin
# Mantenha a importação do GroupAdmin, pois ele é usado como base para CustomGroupAdmin
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.contrib.auth.models import User, Group
from django.utils.html import format_html, escape
from django.urls import reverse
# As importações IntegrityError e transaction não são mais necessárias
# from django.db import IntegrityError, transaction 

from .models import Avatar, GroupProfile, UserProfile
from .forms import AvatarInlineForm

# =====================================================================
# CUSTOMIZAÇÃO DO GRUPO
# =====================================================================

# Desregistra o administrador padrão/anterior do Group
if Group in admin.site._registry:
    admin.site.unregister(Group)

# Inline para o GroupProfile (Mostra Description + Active no form do Group)
class GroupProfileInline(admin.StackedInline):
    model = GroupProfile
    can_delete = False
    verbose_name = "Perfil do Grupo"
    verbose_name_plural = "Perfil do Grupo"
    fk_name = "group"
    max_num = 1
    fields = ("active", "description")
    readonly_fields = ()  # todos editáveis

# Cria uma classe que herda do GroupAdmin padrão e customiza list_display e inline
class CustomGroupAdmin(GroupAdmin):
    inlines = (GroupProfileInline,)
    list_display = ('id', 'name', 'active_display', 'short_description')
    list_per_page = 20

    @admin.display(description="Ativo", boolean=True, ordering="profile__active")
    def active_display(self, obj):
        try:
            return bool(obj.profile.active)
        except Exception:
            # Captura a exceção se o profile ainda não existir (group recém-criado ou importado sem profile)
            return False

    @admin.display(description="Descrição (resumo)")
    def short_description(self, obj):
        try:
            # Acessa o atributo profile diretamente. Se não existir, a exceção é capturada.
            desc = (obj.profile.description or "").strip()
        except Exception:
            desc = ""
        
        if not desc:
            return "-"
        if len(desc) > 80:
            return desc[:77] + "..."
        return desc

    # A função save_model foi removida, pois o GroupProfileInline agora
    # garante a criação do GroupProfile no Admin.
    
# Registra o Group com a customização
admin.site.register(Group, CustomGroupAdmin)


# =====================================================================
# CUSTOMIZAÇÃO DO MODELO USER (PERMANECE INALTERADA)
# =====================================================================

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

# Inline para CPF/Perfil
class UserProfileInline(admin.StackedInline):
    """Inline simples para CPF."""
    model = UserProfile
    can_delete = False
    verbose_name_plural = "Perfil"
    fk_name = "user"
    max_num = 1
    extra = 1
    fields = ("cpf",)

    def has_add_permission(self, request, obj=None):
        return True


# 2. Define o Admin customizado para o modelo User (CustomUserAdmin)
class CustomUserAdmin(UserAdmin):
    list_per_page = 5
    inlines = (UserProfileInline, AvatarInline)

    # Configuração das colunas para a LISTA de usuários
    list_display = (
        'avatar_list_display',
        'id',
        'username',
        'email',
        'cpf_display',
        'first_name',
        'last_name',
        'is_staff'
    )

    # Adiciona 'id' e os métodos de preview a readonly_fields
    readonly_fields = UserAdmin.readonly_fields + ('id', 'avatar_preview_in_general', 'avatar_list_display')

    # MÉTODO: Exibe a imagem na lista (List View - 32x32)
    # Exibe o avatar na aba Geral (64x64)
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
            # CORREÇÃO APLICADA AQUI
            url = reverse("app_users:users-avatar", args=[obj.id])

            return format_html(
                '<img src="{}" width="32" height="32" style="border-radius: 5px; object-fit: cover;" />',
                escape(url)
            )
        else:
            return format_html(
                '<span style="display:inline-block; width:32px; height:32px; line-height:32px; text-align:center; font-size:16px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )

    @admin.display(description="CPF")
    def cpf_display(self, obj):
        """
        Exibe o CPF cadastrado no perfil (ou '-' se ausente).
        """
        try:
            return obj.profile.cpf
        except Exception:
            return "-"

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
            # CORREÇÃO APLICADA AQUI
            url = reverse("app_users:users-avatar", args=[obj.id])

            return format_html(
                '<img src="{}" width="64" height="64" style="border-radius: 5px;" />',
                escape(url)
            )
        else:
            return format_html(
                '<span style="display:inline-block; width:64px; height:64px; line-height:64px; text-align:center; font-size:32px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )

    # CORREÇÃO DA ABA GERAL: Implementa o LAYOUT, remove o avatar e ajusta ID/Username
    def get_fieldsets(self, request, obj=None):

        if obj:
            # Layout customizado para a tela de edição (apenas quando o objeto existe)
            fieldsets = (
                # 1. ABA GERAL: Campos em linhas separadas para melhor alinhamento
                (None, {
                    'fields': (
                        'id',       # <--- Agora em uma linha separada
                        'username', # <--- Agora em uma linha separada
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
        inlines = self.get_inline_instances(request, obj)

        if obj is None:
            # Na criação, exibe apenas o inline do perfil para capturar CPF
            for inline in inlines:
                if isinstance(inline, UserProfileInline):
                    yield inline.get_formset(request, obj), inline
            return

        for inline in inlines:
            yield inline.get_formset(request, obj), inline


# 3. REGISTRO
if User in admin.site._registry:
    del admin.site._registry[User]

admin.site.register(User, CustomUserAdmin)
