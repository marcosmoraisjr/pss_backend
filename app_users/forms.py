# app_users/forms.py (COMPLETO E CORRIGIDO)
from django import forms
from .models import Avatar # 🚨 CORREÇÃO: Importa Avatar (e não Profile)

from io import BytesIO
from PIL import Image, ImageOps

# Tipos de conteúdo aceitos
ALLOWED_CT = ("image/jpeg", "image/png", "image/webp")

# 🚨 CORREÇÃO: Renomeado para AvatarInlineForm e usa o modelo Avatar
class AvatarInlineForm(forms.ModelForm):
    avatar_upload = forms.FileField(required=False, help_text="JPEG/PNG/WebP até ~3MB.")

    class Meta:
        model = Avatar # 🚨 CORREÇÃO: Modelo Avatar
        fields = ("avatar_upload", "avatar_name", "avatar_content_type")

    def clean_avatar_upload(self):
        f = self.cleaned_data.get("avatar_upload")
        if not f:
            return None

        if f.size > 3 * 1024 * 1024:
            raise forms.ValidationError("Imagem maior que 3MB.")

        ct = (getattr(f, "content_type", "") or "").lower()
        if ct not in ALLOWED_CT:
            raise forms.ValidationError("Apenas JPEG/PNG/WebP.")

        return f

    @staticmethod
    def _prepare_avatar(file_obj, size=128):
        # ... (lógica de redimensionamento 128x128 mantida e correta)
        img = Image.open(file_obj)
        img = ImageOps.exif_transpose(img) 

        w, h = img.size
        m = min(w, h)
        left = (w - m) // 2
        top = (h - m) // 2
        img = img.crop((left, top, left + m, top + m))

        img = img.resize((size, size), Image.LANCZOS)

        out = BytesIO()
        img.save(out, format="WEBP", quality=85, method=6)
        data = out.getvalue()
        out.close()

        content_type = "image/webp"
        filename = f"avatar_{size}.webp"
        return data, content_type, filename

    def save(self, commit=True):
        """
        Sobrescreve o save. O Admin chama este método.
        Quando um arquivo é enviado, ele processa o binário e atualiza o objeto Avatar.
        """
        # obj é a instância do Avatar (nova ou existente)
        obj = super().save(commit=False)
        f = self.cleaned_data.get("avatar_upload")

        # 💡 CORREÇÃO CRÍTICA: Somente atualiza os campos binários se um NOVO arquivo foi enviado.
        if f: 
            data, ct, fname = self._prepare_avatar(f, size=128)
            obj.avatar_bytes = data
            obj.avatar_content_type = ct
            obj.avatar_name = getattr(f, "name", f"avatar_{obj.user.username}")
        # Se f for None, os campos obj.avatar_bytes, obj.avatar_content_type e obj.avatar_name 
        # (que vieram do super().save) MANTÊM o valor do banco de dados, o que é o comportamento desejado.
        
        if commit:
            obj.save() # Esta chamada agora salva o objeto Avatar diretamente.
        return obj