# app_dashboard/views.py
from django.shortcuts import render
from django.contrib import admin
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
def dashboard1_view(request):
    ctx = admin.site.each_context(request)
    ctx["title"] = "Dashboard"
    return render(request, "app_dashboard/dashboard1.html", ctx)

@staff_member_required
def dashboard2_view(request):
    ctx = admin.site.each_context(request)
    ctx["title"] = "Dashboard 2"
     # injeção opcional - altere as URLs conforme seu projeto
    ctx["metrics_url"] = "/api/v1/raffles/metrics/"
    ctx["metrics_active_raffles_url"] = "/api/v1/metrics/active-raffles/"
    return render(request, "app_dashboard/dashboard2.html", ctx)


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