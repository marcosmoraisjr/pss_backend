# app_dashboard/views.py
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.admin.models import LogEntry
from django.urls import reverse, NoReverseMatch
from django.utils import timezone

# imports para queries/agregações seguras
from django.db.models import Count, Q



def find_admin_changelist_for_modelname_substrings(*substrings):
    """
    Procura no admin.site._registry um model cujo model_name ou app_label contenha
    qualquer uma das substrings (case-insensitive). Retorna a URL do changelist (reverse)
    ou None.
    """
    for model in admin.site._registry.keys():
        app_label = model._meta.app_label.lower()
        model_name = model._meta.model_name.lower()
        for s in substrings:
            ss = s.lower()
            if ss in model_name or ss in app_label:
                try:
                    return reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")
                except NoReverseMatch:
                    continue
    return None


@staff_member_required
def admin_dashboard_view(request):
    """
    Renderiza o dashboard dentro do layout do admin.
    Adiciona 'recent_actions' ao contexto para o include admin/includes/recent_actions.html.
    """
    ctx = admin.site.each_context(request)

    # Resolve URL do endpoint de métricas (tentar namespace primeiro)
    try:
        metrics_url = reverse("app_dashboard:admin_dashboard_metrics")
    except NoReverseMatch:
        try:
            metrics_url = reverse("admin_dashboard_metrics")
        except NoReverseMatch:
            metrics_url = "/admin/dashboard/metrics/"


    # Pega as últimas ações do admin (LogEntry)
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

    return JsonResponse()
