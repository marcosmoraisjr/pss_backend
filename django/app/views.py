# app/views.py
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.db.models import Q, F
from django.contrib.auth import get_user_model


@login_required
def scalar_docs_view(request):
    """
    Renderiza a documentação da API usando Scalar consumindo o schema OpenAPI JSON.
    """
    schema_url = request.build_absolute_uri(reverse("schema-json"))
    return TemplateResponse(request, "scalar_docs.html", {"schema_url": schema_url})


@login_required
def dashboard(request):
    return HttpResponse(f"Bem-vindo, {request.user.get_username()}! (Painel de Controle)")


@staff_member_required
def admin_dashboard_view(request):
    """
    Página visual do dashboard em templates/admin/dashboard.html
    Mantém o contexto padrão do Admin/Jazzmin usando each_context.
    """
    context = admin.site.each_context(request)
    context.update({"title": "Dashboard"})
    return TemplateResponse(request, "admin/dashboard.html", context)

