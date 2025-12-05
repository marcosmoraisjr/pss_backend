import base64
from django.contrib import admin
from django.utils.html import format_html
from django import forms

from .models import Company

# --------------------------------------------------------
# Formulário customizado para o admin: permite upload de arquivo
# O campo logo_file é usado para receber o upload e popular os campos
# logo_data / logo_filename / logo_content_type / logo_size no model.
# --------------------------------------------------------
class CompanyAdminForm(forms.ModelForm):
    logo_file = forms.FileField(required=False, help_text='Envie novo logo para armazenar no banco.')

    class Meta:
        model = Company
        exclude = []

    def save(self, commit=True):
        instance = super().save(commit=False)
        f = self.cleaned_data.get('logo_file')
        if f:
            data = f.read()
            instance.logo_data = data
            instance.logo_filename = getattr(f, 'name', None)
            instance.logo_content_type = getattr(f, 'content_type', None)
            instance.logo_size = len(data)
        if commit:
            instance.save()
        return instance

# --------------------------------------------------------
# Registro no admin
# --------------------------------------------------------
@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    form = CompanyAdminForm

    list_display = ('name', 'tax_id', 'city', 'is_active', 'whatsapp', 'logo_thumbnail')
    readonly_fields = ('created_at', 'updated_at', 'deleted_at',
                       'logo_filename', 'logo_content_type', 'logo_size', 'logo_preview')

    fieldsets = (
        (None, {'fields': ('name', 'legal_name', 'tax_id', 'registration_number', 'is_active')}),
        ('Contato', {'fields': ('email', 'phone', 'whatsapp', 'website')}),
        ('Endereço', {'fields': ('street', 'number', 'complement', 'neighborhood', 'city', 'state', 'postal_code', 'country')}),
        ('Logo', {'fields': ('logo_file', 'logo_filename', 'logo_content_type', 'logo_size', 'logo_preview')}),
        ('Informações Complementares', {'fields': ('notes', 'created_at', 'updated_at', 'deleted_at')}),
    )

    # --------------------------------------------------------
    # 🔥 TRECHO RESPONSÁVEL POR ESCONDER O BOTÃO "ADICIONAR" 🔥
    #
    # Regra: quando já existir pelo menos 1 registro na tabela Company,
    # o botão "Adicionar" do Django Admin será ocultado.
    #
    # Para DESATIVAR essa restrição (permitir múltiplas empresas):
    # - Comente todo o método has_add_permission abaixo (ou apenas as linhas dentro)
    #
    # Exemplo para DESATIVAR:
    # # def has_add_permission(self, request):
    # #     if Company.objects.exists():
    # #         return False
    # #     return super().has_add_permission(request)
    #
    # --------------------------------------------------------
    def has_add_permission(self, request):
        # --- MODO "APENAS UMA EMPRESA" ---
        if Company.objects.exists():
            return False  # oculta botão "Adicionar" no admin
        # ---------------------------------
        return super().has_add_permission(request)
    # --------------------------------------------------------

    # Permite delete normalmente (se preferir bloquear, retorne False aqui)
    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj)

    # --------------------------------------------------------
    # Helpers de preview do logo (usados em list_display e readonly_fields)
    # --------------------------------------------------------
    def logo_preview(self, obj):
        if not obj or not obj.logo_data:
            return "(sem logo)"
        try:
            b64 = base64.b64encode(obj._get_logo_bytes()).decode('ascii')
            return format_html(
                '<img src="data:{};base64,{}" style="max-height:150px; max-width:300px; object-fit:contain;" />',
                obj.logo_content_type or 'image/*', b64
            )
        except Exception:
            return "(erro ao gerar preview)"
    logo_preview.short_description = 'Preview do logo'

    def logo_thumbnail(self, obj):
        if not obj or not obj.logo_data:
            return ''
        try:
            b64 = base64.b64encode(obj._get_logo_bytes()).decode('ascii')
            return format_html(
                '<img src="data:{};base64,{}" style="height:40px; width:auto; object-fit:contain;" />',
                obj.logo_content_type or 'image/*', b64
            )
        except Exception:
            return ''
    logo_thumbnail.short_description = 'Logo'
