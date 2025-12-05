# app_users/views_contact.py
from django import forms
from django.conf import settings
from django.contrib import messages, admin as django_admin
from django.core.mail import send_mail, BadHeaderError
from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required


class ContactForm(forms.Form):
    nome = forms.CharField(
        label="Seu nome",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Seu nome"})
    )
    email = forms.EmailField(
        label="Seu e-mail",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "voce@exemplo.com"})
    )
    assunto = forms.CharField(
        label="Assunto",
        max_length=200,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Assunto"})
    )
    mensagem = forms.CharField(
        label="Mensagem",
        widget=forms.Textarea(attrs={"rows": 6, "class": "form-control", "placeholder": "Descreva sua dúvida ou problema..."})
    )
    anexar_contexto = forms.BooleanField(
        label="Enviar informações técnicas (navegador/data/hora)",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
        help_text="Ajuda o suporte a entender o ambiente."
    )


def _handle_submit(request, form):
    """Envia o e-mail de suporte."""
    if not form.is_valid():
        messages.error(request, "Por favor, corrija os campos destacados.")
        return False

    nome = form.cleaned_data["nome"]
    email = form.cleaned_data["email"]
    assunto = form.cleaned_data["assunto"]
    mensagem = form.cleaned_data["mensagem"]
    anexar = form.cleaned_data["anexar_contexto"]

    support_to = getattr(settings, "SUPPORT_EMAIL", settings.DEFAULT_FROM_EMAIL)
    titulo = f"[PSS] Contato de Suporte — {assunto}"
    corpo = (
        f"Nome: {nome}\n"
        f"E-mail: {email}\n"
        f"Data/Hora: {timezone.now().astimezone().strftime('%d/%m/%Y %H:%M:%S %Z')}\n\n"
        f"Mensagem:\n{mensagem}\n"
    )

    if anexar:
        user_agent = request.META.get("HTTP_USER_AGENT", "-")
        ip = request.META.get("REMOTE_ADDR", "-")
        corpo += f"\n---\nContexto técnico\nIP: {ip}\nUser-Agent: {user_agent}\n"

    try:
        send_mail(
            subject=titulo,
            message=corpo,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[support_to],
            fail_silently=False,
        )
        messages.success(request, "✅ Mensagem enviada com sucesso. Nossa equipe entrará em contato.")
        return True

    except BadHeaderError:
        messages.error(request, "Erro ao enviar o e-mail. Cabeçalho inválido detectado.")
        return False

    except Exception as e:
        messages.error(request, f"Ocorreu um erro inesperado: {e}")
        return False


@staff_member_required
def contato_suporte_admin(request):
    """Exibe o formulário de contato dentro do layout do Django Admin (Jazzmin)."""
    if request.method == "POST":
        form = ContactForm(request.POST)
        if _handle_submit(request, form):
            return redirect("admin_contato")
    else:
        initial = {}
        if request.user.is_authenticated:
            initial["nome"] = request.user.get_full_name() or request.user.get_username()
            initial["email"] = getattr(request.user, "email", "") or ""
        form = ContactForm(initial=initial)

    context = django_admin.site.each_context(request)
    context.update({
        "title": "Suporte",
        "form": form,
        "available_apps": django_admin.site.get_app_list(request),
    })
    return render(request, "app_users/suporte_form.html", context)


def contato_suporte(request):
    """Versão pública (fora do admin) — opcional."""
    if request.method == "POST":
        form = ContactForm(request.POST)
        if _handle_submit(request, form):
            return redirect("contato_suporte")
    else:
        form = ContactForm()
    
    return render(request, "app_users/suporte_form.html", {"form": form, "title": "Suporte"})