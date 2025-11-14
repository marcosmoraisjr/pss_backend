# app_users/forms.py 
from django import forms
from .models import Avatar # 🚨 MUDANÇA: Importa Avatar

from io import BytesIO
from PIL import Image, ImageOps

# Tipos de conteúdo aceitos
ALLOWED_CT = ("image/jpeg", "image/png", "image/webp")

# 🚨 MUDANÇA: Renomeado para AvatarInlineForm
class AvatarInlineForm(forms.ModelForm):
    avatar_upload = forms.FileField(required=False, help_text="JPEG/PNG/WebP até ~3MB.")

    class Meta:
        model = Avatar # 🚨 MUDANÇA: Usa o modelo Avatar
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
    def _prepare_avatar(file_obj, size=256):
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
        obj = super().save(commit=False)
        f = self.cleaned_data.get("avatar_upload")

        if f:
            data, ct, fname = self._prepare_avatar(f, size=256)
            obj.avatar_bytes = data
            obj.avatar_content_type = ct
            obj.avatar_name = getattr(f, "name", f"avatar_{obj.user.username}")
        
        if commit:
            obj.save()
        return obj