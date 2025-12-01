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

@staff_member_required
def meu_dashboard_view(request):
    """
    Renderiza o dashboard simples (dashboard2.html).
    URL: /admin/dashboard/dash/
    """
    # CORREÇÃO: Usar o caminho do template dentro do app
    return render(request, 'app_dashboard/dashboard2.html', {})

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
    Renderiza o dashboard principal.
    URL: /admin/dashboard/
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
        # Se LogEntry não estiver pronta (por causa de migrações ou startup),
        # evite falhar e retorne uma lista vazia.
        recent_actions = []

    ctx.update({
        "title": "Dashboard",
        "subtitle": "Visão geral do sistema",
        "site_title": getattr(admin.site, 'site_title', "PSS"),
        "site_header": getattr(admin.site, 'site_header', "Porto Seguro da Sorte"),
        "metrics_url": metrics_url,
        "recent_actions": recent_actions,
        # Você pode adicionar URLs de atalho aqui se precisar, como
        # "new_users_url": find_admin_changelist_for_modelname_substrings("user"),
    })
    
    # CORREÇÃO CRÍTICA: Mudar o caminho do template para o local correto
    # Se você quiser que o caminho /admin/dashboard/ use o seu dashboard1.html customizado:
    return render(request, "app_dashboard/dashboard1.html", ctx) # <-- APONTA PARA app_dashboard/templates/app_dashboard/dashboard1.html

@staff_member_required
def dashboard_completo_view(request):
    """
    Renderiza o dashboard completo (usando o mesmo dashboard1.html, ou outro template se for diferente).
    URL: /admin/dashboard/completo/
    """
    # A lógica deve ser similar ao admin_dashboard_view, se você estiver usando o layout do admin.
    ctx = admin.site.each_context(request)
    ctx.update({
        "title": "Dashboard Completo",
        "subtitle": "Visualização aprofundada",
    })
    
    # Neste caso, vamos renderizar o template 'dashboard1.html' ou 'dashboard2.html' novamente,
    # dependendo de qual template você quer que seja o "completo".
    # Vou assumir que você quer usar o dashboard1.html para essa rota também.
    return render(request, 'app_dashboard/dashboard1.html', ctx)


# NOTE: A view admin_dashboard_metrics não precisa de correção, pois não chama render().
@staff_member_required
def admin_dashboard_metrics(request):
    # Sua lógica de métricas (função que retorna JSON)
    # Tentei inferir o que você pode estar fazendo, mas vou usar um retorno simples.
    
    # Você deve obter ou criar o Model que armazena suas estatísticas
    # Exemplo: Importar Model da sua app_raffles ou app_users
    
    # Exemplo de lógica (APENAS UM PLACEHOLDER)
    try:
        # Importações dentro da função são menos perigosas, mas melhor
        # seria ter a referência ao modelo globalmente se for seguro.
        # Não posso importar modelos aqui, pois não tenho seu código.
        # Supondo que você tem um modelo Raffle (app_raffles) e User (app_users)
        
        # Total de usuários
        # from app_users.models import User 
        # total_users = User.objects.count()

        # Total de rifas ativas
        # from app_raffles.models import Raffle
        # active_raffles = Raffle.objects.filter(status='active').count()

        data = {
            "total_users": 1000, # Valor mockado
            "active_raffles": 5, # Valor mockado
            "last_login_avg": 7, # Valor mockado (média de dias)
            "updated_at": timezone.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    except Exception as e:
        print(f"Erro ao calcular métricas: {e}")
        data = {
            "error": "Erro ao carregar dados",
            "details": str(e)
        }
        return JsonResponse(data, status=500)
    
    return JsonResponse(data)