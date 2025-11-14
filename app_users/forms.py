# app_users/forms.py (COMPLETO E CORRIGIDO)
from django import forms
from .models import Profile # IMPORTA O MODELO LOCAL AGORA

from io import BytesIO
from PIL import Image, ImageOps

ALLOWED_CT = ("image/jpeg", "image/png", "image/webp")

class ProfileInlineForm(forms.ModelForm):
    avatar_upload = forms.FileField(required=False, help_text="JPEG/PNG/WebP até ~3MB.")

    class Meta:
        model = Profile
        fields = ("avatar_upload", "avatar_name", "avatar_content_type")

    def clean_avatar_upload(self):
        f = self.cleaned_data.get("avatar_upload")
        if not f:
            return None

        # Tamanho máximo ~3MB
        if f.size > 3 * 1024 * 1024:
            raise forms.ValidationError("Imagem maior que 3MB.")

        ct = (getattr(f, "content_type", "") or "").lower()
        if ct not in ALLOWED_CT:
            raise forms.ValidationError("Apenas JPEG/PNG/WebP.")

        return f

    @staticmethod
    def _prepare_avatar(file_obj, size=256):
        """
        Abre a imagem, corrige rotação EXIF, faz crop central para quadrado,
        redimensiona para size x size, e retorna bytes em WebP.
        """
        # Garante leitura do início do arquivo
        try:
            file_obj.seek(0)
        except Exception:
            pass

        img = Image.open(file_obj)
        # Corrige rotação baseada no EXIF (se houver)
        img = ImageOps.exif_transpose(img)

        # Converte para modo com alpha preservado quando possível (WebP suporta)
        if img.mode not in ("RGB", "RGBA"):
            # Se tiver alpha, convertendo para RGBA; senão, RGB
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")

        # Crop central para quadrado
        w, h = img.size
        m = min(w, h)
        left = (w - m) // 2
        top = (h - m) // 2
        img = img.crop((left, top, left + m, top + m))

        # Redimensiona (alto padrão)
        img = img.resize((size, size), Image.LANCZOS)

        # Exporta como WebP (leve, com suporte a alpha)
        out = BytesIO()
        # quality 85 e method 6 dão bom equilíbrio entre qualidade e tamanho
        img.save(out, format="WEBP", quality=85, method=6)
        data = out.getvalue()
        out.close()

        content_type = "image/webp"
        filename = f"avatar_{size}.webp"
        return data, content_type, filename

    def save(self, commit=True):
        """
        Salva o Profile com redimensionamento e substituição do avatar anterior, se houver.
        """
        obj = super().save(commit=False)
        f = self.cleaned_data.get("avatar_upload")

        # Se o usuário enviou um novo arquivo, substitui o avatar atual
        if f:
            data, ct, fname = self._prepare_avatar(f, size=256)
            obj.avatar_bytes = data
            obj.avatar_content_type = ct
            obj.avatar_name = getattr(f, "name", None) or fname

        # Se o usuário marcou para remover o avatar (upload vazio)
        elif "avatar_upload" in self.changed_data and not f:
            obj.avatar_bytes = None
            obj.avatar_content_type = None
            obj.avatar_name = None

        if commit:
            obj.save()
        return obj