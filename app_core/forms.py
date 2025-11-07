from django import forms
from .models import Profile

class ProfileInlineForm(forms.ModelForm):
    avatar_upload = forms.FileField(required=False, help_text="JPEG/PNG/WebP até ~3MB.")
    class Meta:
        model = Profile
        fields = ("avatar_upload", "avatar_name", "avatar_content_type")
    def clean_avatar_upload(self):
        f = self.cleaned_data.get("avatar_upload")
        if not f: return None
        if f.size > 3 * 1024 * 1024:
            raise forms.ValidationError("Imagem maior que 3MB.")
        ct = (getattr(f, "content_type", "") or "").lower()
        if not any(t in ct for t in ("image/jpeg","image/png","image/webp")):
            raise forms.ValidationError("Apenas JPEG/PNG/WebP.")
        return f
    def save(self, commit=True):
        obj = super().save(commit=False)
        f = self.cleaned_data.get("avatar_upload")
        if f:
            obj.avatar_name = f.name
            obj.avatar_content_type = getattr(f, "content_type", "application/octet-stream")
            obj.avatar_bytes = f.read()
        if commit: obj.save()
        return obj
