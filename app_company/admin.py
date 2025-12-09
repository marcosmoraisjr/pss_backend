import base64
from django.contrib import admin
from django.utils.html import format_html
from django import forms

from .models import Company

# --------------------------------------------------------
# Formulário customizado para o admin: permite upload de arquivo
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
# REMOVEMOS O DECORADOR @admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    form = CompanyAdminForm

    # CORREÇÃO: id_code adicionado para aparecer na lista
    list_display = ('id_code', 'name', 'tax_id', 'city', 'is_active', 'whatsapp', 'logo_thumbnail')
    
    # CORREÇÃO: id_code adicionado para ser exibido na edição (somente leitura)
    readonly_fields = ('id_code', 'created_at', 'updated_at', 'deleted_at',
                       'logo_filename', 'logo_content_type', 'logo_size', 'logo_preview')

    fieldsets = (
        (
            None, 
            {
                "fields": (
                    "id_code", # CORREÇÃO: id_code adicionado ao fieldset
                    "name", 
                    "legal_name", 
                    "tax_id", 
                    "registration_number", 
                    "is_active"
                )
            }
        ),
        ('Contato', {'fields': ('email', 'phone', 'whatsapp', 'website')}),
        ('Endereço', {'fields': ('street', 'number', 'complement', 'neighborhood', 'city', 'state', 'postal_code', 'country')}),
        ('Logo', {'fields': ('logo_file', 'logo_filename', 'logo_content_type', 'logo_size', 'logo_preview')}),
        ('Informações Complementares', {'fields': ('notes', 'created_at', 'updated_at', 'deleted_at')}),
    )

    # ... has_add_permission e has_delete_permission permanecem inalterados ...
    def has_add_permission(self, request):
        if Company.objects.exists():
            return False  # oculta botão "Adicionar" no admin
        return super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj)

    # --------------------------------------------------------
    # Helpers de preview do logo
    # --------------------------------------------------------
    def logo_preview(self, obj):
        if not obj or not obj.logo_data:
            return "(sem logo)"
        try:
            b64 = base64.b64encode(obj.get_logo_bytes()).decode('ascii')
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
            b64 = base64.b64encode(obj.get_logo_bytes()).decode('ascii')
            return format_html(
                '<img src="data:{};base64,{}" style="height:40px; width:auto; object-fit:contain;" />',
                obj.logo_content_type or 'image/*', b64
            )
        except Exception:
            return ''
    logo_thumbnail.short_description = 'Logo'
    
# CORREÇÃO: Registro explícito para evitar problemas de autoreload/duplo registro
admin.site.register(Company, CompanyAdmin)