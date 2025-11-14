# app_users/admin.py (CORRIGIDO: GARANTE EXIBIÇÃO NA EDIÇÃO)
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
# Importa o Profile e o ProfileInlineForm
from .models import Profile
from .forms import ProfileInlineForm 


# 1. Define o StackedInline para o modelo Profile
class ProfileInline(admin.StackedInline):
    """
    Define como o modelo Profile será exibido dentro da interface do Usuário.
    """
    model = Profile
    # O OneToOneField não pode ser removido, então can_delete é False
    can_delete = False
    verbose_name_plural = 'Perfil'
    fk_name = 'user'
    
    # Usa o form personalizado para upload
    form = ProfileInlineForm 
    
    # Define os campos visíveis (e a ordem)
    # Certifique-se de que 'user_avatar' está definido como @property em app_users/models.py
    fields = (('avatar_upload', 'user_avatar'), 'avatar_name', 'avatar_content_type')
    
    # Garante que os campos que salvamos no Profile não possam ser editados manualmente
    readonly_fields = ('user_avatar', 'avatar_name', 'avatar_content_type')
    
    # É recomendado usar max_num=1 para OneToOneField
    max_num = 1


# 2. Define o Admin customizado para o modelo User
# Desregistra o UserAdmin padrão para poder usar a versão customizada
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass 

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Substitui o UserAdmin padrão para adicionar o ProfileInline.
    """
    # 🔑 CHAVE: Adiciona o ProfileInline na lista de inlines
    inlines = (ProfileInline,)
    
    # 🚨 REMOVIDA A LÓGICA DE OCULTAR O INLINE:
    # Ao remover o método 'get_formsets_with_inlines', garantimos que o Admin
    # exiba o inline tanto na criação (com o botão '+ New Profile') quanto na edição.