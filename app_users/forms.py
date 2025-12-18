# app_users/forms.py (CÓDIGO COMPLETO E CORRIGIDO - salva PNG 128x128)
from django import forms
from .models import UserProfile
from io import BytesIO
from PIL import Image, ImageOps
import time

# Tipos de conteúdo aceitos (MIME types)
ALLOWED_CT = ("image/jpeg", "image/png", "image/webp")

# Converte a tupla em uma string para o atributo 'accept' do HTML
ALLOWED_ACCEPT_STRING = ",".join(ALLOWED_CT)  # Resultado: "image/jpeg,image/png,image/webp"


class AvatarInlineForm(forms.ModelForm):
    """
    Formulário usado para o inline do Admin.
    Implementa o filtro de arquivos (accept attribute).
    """
    # IMPLEMENTAÇÃO DO FILTRO DE ARQUIVOS
    avatar_upload = forms.FileField(
        required=False,
        help_text="JPEG/PNG/WebP até ~3MB.",
        widget=forms.FileInput(attrs={'accept': ALLOWED_ACCEPT_STRING})
    )

    class Meta:
        model = UserProfile
        fields = ("avatar_upload",)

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
        """
        Processa a imagem (crop centrado, resize, converte para PNG).
        Retorna: (bytes, content_type, filename)
        """
        try:
            file_obj.seek(0)
        except Exception:
            pass

        img = Image.open(file_obj)
        img = ImageOps.exif_transpose(img)

        # Garante modo compatível para PNG (mantém alfa se presente)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")

        w, h = img.size
        m = min(w, h)
        left = (w - m) // 2
        top = (h - m) // 2
        img = img.crop((left, top, left + m, top + m))

        img = img.resize((size, size), Image.LANCZOS)

        out = BytesIO()
        # Salva como PNG. optimize=True ajuda na compactação; compress_level=6 é um bom balanço.
        img.save(out, format="PNG", optimize=True, compress_level=6)
        data = out.getvalue()
        out.close()

        content_type = "image/png"
        filename = f"avatar_{size}.png"
        return data, content_type, filename

    def save(self, commit=True):
        """
        Salva o Avatar no banco, renomeando o campo avatar_name para avatar_{user_id}.png.
        Se user_id não estiver disponível, tenta usar username; se nenhum disponível, usa timestamp.
        """
        obj = super().save(commit=False)
        f = self.cleaned_data.get("avatar_upload")

        if f:
            data, ct, _ = self._prepare_avatar(f, size=128)
            obj.avatar_bytes = data
            obj.avatar_content_type = ct

            # tenta obter user_id (campo direto do modelo: user_id) — é o mais seguro
            user_id = getattr(obj, "user_id", None)
            # se user_id não estiver disponível, tenta acessar obj.user.pk / obj.user.id
            if not user_id:
                try:
                    user = getattr(obj, "user", None)
                    if user is not None:
                        user_id = getattr(user, "pk", None) or getattr(user, "id", None)
                except Exception:
                    user_id = None

            if user_id:
                obj.avatar_name = f"avatar_{user_id}.png"
            else:
                # fallback para username se houver
                username = None
                try:
                    user = getattr(obj, "user", None)
                    if user is not None:
                        username = getattr(user, "username", None)
                except Exception:
                    username = None

                if username:
                    obj.avatar_name = f"avatar_{username}.png"
                else:
                    # fallback final: timestamp para garantir unicidade
                    ts = int(time.time())
                    obj.avatar_name = f"avatar_temp_{ts}.png"

        elif "avatar_upload" in self.changed_data and not f:
            # remove avatar quando o campo foi alterado para vazio
            obj.avatar_bytes = None
            obj.avatar_content_type = None
            obj.avatar_name = None

        if commit:
            obj.save()

            # Correção pós-save: caso user_id estivesse ausente na criação mas foi vinculado depois,
            # atualizamos avatar_name para refletir avatar_{user_id}.png
            try:
                user_id_after = getattr(obj, "user_id", None)
                expected_name = f"avatar_{user_id_after}.png" if user_id_after else None
                if user_id_after and obj.avatar_name != expected_name:
                    obj.avatar_name = expected_name
                    obj.save(update_fields=["avatar_name"])
            except Exception:
                # não interrompe o fluxo principal em caso de erro aqui
                pass

        return obj