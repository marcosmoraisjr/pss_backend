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

from app_raffles.models import Raffle, RaffleNumber, RaffleSellerLink


@login_required
def scalar_docs_view(request):
    """
    Renderiza a documentação da API usando Scalar consumindo o schema OpenAPI JSON.
    """
    schema_url = request.build_absolute_uri(reverse("schema-json"))
    return TemplateResponse(request, "scalar_docs.html", {"schema_url": schema_url})


@login_required
def dashboard(request):
    return HttpResponse(f"Bem-vindo, {request.user.username}! (Painel de Controle)")


@staff_member_required
def admin_dashboard_view(request):
    """
    Página visual do dashboard em templates/admin/dashboard.html
    Mantém o contexto padrão do Admin/Jazzmin usando each_context.
    """
    context = admin.site.each_context(request)
    context.update({"title": "Dashboard"})
    return TemplateResponse(request, "admin/dashboard.html", context)


@staff_member_required
def dashboard_metrics(request):
    """
    JSON para os cards/gráficos:
      - Rifas: ATIVA vs ENCERRADA
      - Bilhetes (somente rifas ATIVAS): livres, reservados, vendidos, total
      - TOP-5 vendedores (acumulado por RaffleSellerLink.attributed_orders)
    """
    now = timezone.now()

    # Rifas
    open_count = Raffle.objects.filter(status=Raffle.Status.ATIVA).count()
    closed_count = Raffle.objects.filter(status=Raffle.Status.ENCERRADA).count()
    total_raffles = Raffle.objects.count()

    # Bilhetes — rifas ATIVAS
    tickets_qs = RaffleNumber.objects.filter(raffle__status=Raffle.Status.ATIVA)
    tickets_em_aberto = tickets_qs.count()
    tickets_vendidos  = tickets_qs.filter(sold_to_user__isnull=False).count()
    tickets_em_caixa  = tickets_qs.filter(reserved_until__gt=now).count()
    tickets_a_venda   = tickets_qs.filter(
        sold_to_user__isnull=True
    ).filter(
        Q(reserved_until__isnull=True) | Q(reserved_until__lte=now)
    ).count()

    # TOP-5 vendedores (acumulado)
    top_links = (
        RaffleSellerLink.objects
        .select_related("seller_user", "raffle")
        .filter(is_active=True)
        .order_by(F("attributed_orders").desc(nulls_last=True), "-updated_at", "id")[:5]
    )
    top_sellers = []
    for link in top_links:
        user = link.seller_user
        if user and hasattr(user, "get_full_name") and user.get_full_name():
            seller_name = user.get_full_name()
        elif user and getattr(user, "username", None):
            seller_name = user.username
        else:
            seller_name = "Vendedor"

        top_sellers.append({
            "seller": seller_name,
            "raffle": getattr(link.raffle, "title", f"Rifa #{getattr(link.raffle, 'id', '')}"),
            "code": link.code,
            "orders": int(link.attributed_orders or 0),
        })

    return JsonResponse({
        "raffles": {"open": open_count, "closed": closed_count, "total": total_raffles},
        "tickets": {
            "em_aberto": tickets_em_aberto,
            "a_venda": tickets_a_venda,
            "em_caixa": tickets_em_caixa,
            "vendidos": tickets_vendidos,
        },
        "top_sellers": top_sellers,
    })
