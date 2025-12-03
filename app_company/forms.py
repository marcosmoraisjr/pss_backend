from django import forms
from .models import Company

class CompanyForm(forms.ModelForm):
    # campo extra para upload via formulário (não mapeado diretamente ao BinaryField)
    logo_file = forms.FileField(required=False, help_text='Envie um arquivo de imagem para o logo.')

    class Meta:
        model = Company
        fields = [
            'name', 'legal_name', 'tax_id', 'email', 'phone', 'whatsapp', 'website',
            'street','number','complement','neighborhood','city','state','postal_code','country','notes','is_active'
        ]
