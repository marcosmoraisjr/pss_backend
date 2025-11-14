# app_users/admin.py 
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Avatar # 🚨 MUDANÇA: Importa Avatar
from .forms import AvatarInlineForm # 🚨 MUDANÇA: Importa AvatarInlineForm


# 1. Define o StackedInline para o modelo Avatar
class AvatarInline(admin.StackedInline): # 🚨 MUDANÇA: Renomeado para AvatarInline
    """ Define o formulário Inline para a aba 'Avatar' """
    model = Avatar # 🚨 MUDANÇA: Modelo Avatar
    can_delete = False
    verbose_name_plural = 'Avatar'
    # 🚨 CORREÇÃO: fk_name deve ser o nome do campo no modelo Avatar
    fk_name = 'user' 
    max_num = 1
    
    form = AvatarInlineForm # 🚨 MUDANÇA: Form AvatarInlineForm
    
    # Campos que exibem o upload e a prévia do avatar
    fields = (('avatar_upload', 'user_avatar'), 'avatar_name', 'avatar_content_type')
    readonly_fields = ('user_avatar', 'avatar_name', 'avatar_content_type')
    
    def has_add_permission(self, request, obj=None):
        return False


# 2. Define o Admin customizado para o modelo User (CustomUserAdmin)
class CustomUserAdmin(UserAdmin):
    """
    Substitui o UserAdmin padrão para adicionar:
    1. O AvatarInline (aba 'Avatar').
    2. O ID na aba 'General' na edição.
    """
    inlines = (AvatarInline,) # 🚨 MUDANÇA: Usa AvatarInline
    
    readonly_fields = UserAdmin.readonly_fields + ('id',)

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        
        if obj:
            fieldsets = list(fieldsets)
            fieldset_title, fieldset_options = fieldsets[0]
            fields_list = list(fieldset_options['fields'])
            
            if 'id' not in fields_list:
                fields_list.insert(0, 'id')
                
            fieldset_options['fields'] = tuple(fields_list)
            fieldsets[0] = (fieldset_title, fieldset_options)
            
        return fieldsets

    def get_formsets_with_inlines(self, request, obj=None):
        if obj is None:
            return []
        return super().get_formsets_with_inlines(request, obj)


#  3. REGISTRO FORÇADO: SOLUÇÃO FINAL PARA O AlreadyRegistered
if User in admin.site._registry:
    del admin.site._registry[User]
    
admin.site.register(User, CustomUserAdmin)