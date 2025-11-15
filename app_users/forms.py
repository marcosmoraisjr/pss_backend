# app_users/forms.py (CÓDIGO COMPLETO E CORRIGIDO)
from django import forms
from .models import Avatar 

from io import BytesIO
from PIL import Image, ImageOps

# Tipos de conteúdo aceitos (MIME types)
ALLOWED_CT = ("image/jpeg", "image/png", "image/webp")

# 🚨 Implementação da string de filtro para o atributo 'accept' do HTML
ALLOWED_ACCEPT_STRING = ",".join(ALLOWED_CT) # Resultado: "image/jpeg,image/png,image/webp"


class AvatarInlineForm(forms.ModelForm):
    """
    Formulário usado para o inline do Admin.
    Permite upload de arquivo, trata a conversão para binário/WebP e aplica o filtro de arquivos.
    """
    # 🚨 CORREÇÃO DE FILTRO: Adiciona o atributo 'accept' ao widget FileInput
    avatar_upload = forms.FileField(
        required=False, 
        help_text="JPEG/PNG/WebP até ~3MB.",
        widget=forms.FileInput(attrs={'accept': ALLOWED_ACCEPT_STRING})
    )

    class Meta:
        model = Avatar
        # 🚨 CORREÇÃO CRÍTICA: APENAS o campo de upload (virtual) deve estar aqui.
        # Os campos binários e de metadados são gerados no save().
        fields = ("avatar_upload",) 

    def clean_avatar_upload(self):
        """
        Valida o arquivo de upload (tamanho e tipo).
        """
        f = self.cleaned_data.get("avatar_upload")
        if not f:
            return None

        # Tamanho máximo ~3MB
        if f.size > 3 * 1024 * 1024:
            raise forms.ValidationError("Imagem maior que 3MB.")

        # Valida tipo de conteúdo
        ct = (getattr(f, "content_type", "") or "").lower()
        if ct not in ALLOWED_CT:
            raise forms.ValidationError("Apenas JPEG/PNG/WebP.")

        return f

    @staticmethod
    def _prepare_avatar(file_obj, size=128):
        """
        Processa a imagem: corrige rotação, faz crop, redimensiona e converte para WebP binário.
        """
        try:
            file_obj.seek(0)
        except Exception:
            pass

        img = Image.open(file_obj)
        img = ImageOps.exif_transpose(img) 

        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            
        # Faz crop central para garantir que seja um quadrado
        w, h = img.size
        m = min(w, h)
        left = (w - m) // 2
        top = (h - m) // 2
        img = img.crop((left, top, left + m, top + m))

        # Redimensiona para o tamanho padrão (128x128)
        img = img.resize((size, size), Image.LANCZOS)

        # Exporta como WebP
        out = BytesIO()
        img.save(out, format="WEBP", quality=85, method=6)
        data = out.getvalue()
        out.close()

        content_type = "image/webp"
        filename = f"avatar_{size}.webp"
        return data, content_type, filename


    def save(self, commit=True):
        """
        Sobrescreve o save para processar e armazenar o avatar binário no modelo.
        """
        obj = super().save(commit=False) 
        f = self.cleaned_data.get("avatar_upload")

        # 💡 Se um novo arquivo foi enviado:
        if f: 
            data, ct, fname = self._prepare_avatar(f, size=128)
            obj.avatar_bytes = data
            obj.avatar_content_type = ct
            obj.avatar_name = getattr(f, "name", f"avatar_{obj.user.username}") 

        # Se o campo foi limpo/removido (e o Admin permite isso)
        elif "avatar_upload" in self.changed_data and not f:
            obj.avatar_bytes = None
            obj.avatar_content_type = None
            obj.avatar_name = None

        if commit:
            obj.save()
        return obj