# app_dashboard/views.py
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.admin.models import LogEntry
from django.urls import reverse, NoReverseMatch
from django.utils import timezone


@staff_member_required
def admin_dashboard_view(request):
    """
    Renderiza o dashboard dentro do layout admin.
    Removeu tudo relacionado a rifas e tickets.
    """

    ctx = admin.site.each_context(request)

    # Resolver URL do endpoint de métricas
    try:
        metrics_url = reverse("app_dashboard:admin_dashboard_metrics")
    except NoReverseMatch:
        try:
            metrics_url = reverse("admin_dashboard_metrics")
        except NoReverseMatch:
            metrics_url = "/admin/dashboard/metrics/"

    # Últimas ações do admin
    try:
        recent_actions = (
            LogEntry.objects
            .select_related("user", "content_type")
            .order_by("-action_time")[:12]
        )
    except Exception:
        recent_actions = []

    ctx.update({
        "title": "Dashboard",
        "subtitle": "Visão geral do sistema",
        "site_title": getattr(admin.site, 'site_title', "PSS"),
        "site_header": getattr(admin.site, 'site_header', "Porto Seguro da Sorte"),
        "metrics_url": metrics_url,
        "recent_actions": recent_actions,
        "now": timezone.now(),
    })

    return render(request, "admin/dashboard.html", ctx)


@staff_member_required
def admin_dashboard_metrics(request):
    """
    Endpoint JSON limpo sem rifas, sem tickets.
    Apenas retorna timestamp e pode evoluir depois.
    """

    data = {
        "now": timezone.now().isoformat(),
        "metrics": {},  # estrutura vazia para evitar quebra no front
    }

    return JsonResponse(data, safe=True)
