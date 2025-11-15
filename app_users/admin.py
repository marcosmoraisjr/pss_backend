# app_users/admin.py (CÓDIGO COMPLETO FINAL E CORRIGIDO)
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Avatar # 🚨 CORREÇÃO: Importa Avatar
from .forms import AvatarInlineForm # 🚨 CORREÇÃO: Importa AvatarInlineForm


# 1. Define o StackedInline para o modelo Avatar (A ABA DE FOTO)
class AvatarInline(admin.StackedInline): # 🚨 CORREÇÃO: Usa AvatarInline
    """ Define o formulário Inline para a aba 'Avatar' """
    model = Avatar # 🚨 CORREÇÃO: Modelo Avatar
    can_delete = False
    verbose_name_plural = 'Avatar' # 🚨 CORREÇÃO: Nome da aba
    fk_name = 'user'
    max_num = 1
    
    form = AvatarInlineForm # 🚨 CORREÇÃO: Form AvatarInlineForm
    
    # Esta linha é CRUCIAL para a miniatura aparecer: 
    # 'user_avatar' é a property definida no models.py
    fields = (('avatar_upload', 'user_avatar'), 'avatar_name', 'avatar_content_type')
    readonly_fields = ('user_avatar', 'avatar_name', 'avatar_content_type')
    
    def has_add_permission(self, request, obj=None):
        return False


# 2. Define o Admin customizado para o modelo User (CustomUserAdmin)
class CustomUserAdmin(UserAdmin):
    inlines = (AvatarInline,) # 🚨 CORREÇÃO: Usa AvatarInline
    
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


# 3. REGISTRO FORÇADO:
if User in admin.site._registry:
    del admin.site._registry[User]
    
admin.site.register(User, CustomUserAdmin)