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

# Tente importar modelos se já tiver (mantém compatível)
try:
    from app_raffles.models import Raffle, RaffleNumber
except Exception:
    Raffle = None
    RaffleNumber = None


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

    # localiza dinamicamente changelist das rifas e dos números/bilhetes
    raffles_changelist_url = find_admin_changelist_for_modelname_substrings(
        "raffle", "rifa", "raffles", "rifas"
    ) or reverse("admin:index")

    rafflesnumber_changelist_url = find_admin_changelist_for_modelname_substrings(
        "rafflesnumber", "number", "bilhete", "bilhetes"
    ) or reverse("admin:index")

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
        "raffles_changelist_url": raffles_changelist_url,
        "rafflesnumber_changelist_url": rafflesnumber_changelist_url,
    })
    return render(request, "admin/dashboard.html", ctx)


@staff_member_required
def admin_dashboard_metrics(request):
    """
    Endpoint JSON consumido pelo dashboard.
    Retorna:
      - raffles: open, closed e status_counts (dicionário por status)
      - tickets: métricas de bilhetes (available, sold, reserved, in_box)
      - top_sellers: lista de top sellers
      - top_raffles: top raffles com vendidos e disponíveis
      - now: timestamp
    """
    now = timezone.now()

    # valores padrão
    raffles_open = raffles_closed = 0
    tickets_available = tickets_sold = tickets_reserved = tickets_in_box = 0
    top_sellers = []
    top_raffles = []

    try:
        if Raffle is not None:
            # Ajuste os valores de status se usar outros textos
            # Aqui contamos algumas formas comuns (case-insensitive não é necessário do lado do DB se status for consistente)
            raffles_open = Raffle.objects.filter(status__in=["ACTIVE", "ABERTO", "ativa", "Ativa"]).count()
            raffles_closed = Raffle.objects.filter(status__in=["CLOSED", "ENCERRADA", "encerrada", "Encerrada"]).count()

        if RaffleNumber is not None:
            # vendidos
            tickets_sold = RaffleNumber.objects.filter(sold_to_user__isnull=False).count()

            # reservados (reservado até data futura e não vendido)
            tickets_reserved = RaffleNumber.objects.filter(
                sold_to_user__isnull=True,
                reserved_until__isnull=False,
                reserved_until__gt=now
            ).count()

            # disponíveis para venda: não vendidos e não reservados (ou reserva expirada)
            tickets_available = RaffleNumber.objects.filter(
                sold_to_user__isnull=True
            ).filter(
                Q(reserved_until__isnull=True) | Q(reserved_until__lte=now)
            ).count()

            # "em caixa" — aqui coloquei igual a reservados; ajuste se o significado for outro
            tickets_in_box = tickets_reserved

            # TOP sellers: contar vendas por usuário comprador (sold_to_user)
            top_sellers_qs = (
                RaffleNumber.objects
                .filter(sold_to_user__isnull=False)
                .values('sold_to_user__username')
                .annotate(orders=Count('pk'))
                .order_by('-orders')[:5]
            )
            top_sellers = [
                {"seller": r.get("sold_to_user__username") or "—", "orders": r.get("orders", 0)}
                for r in top_sellers_qs
            ]

            # TOP raffles: para cada rifa contar vendidos e disponíveis (usando related_name 'numbers' se existir)
            # usamos annotate com filters para evitar queries N+1
            top_raffles_qs = (
                Raffle.objects
                .annotate(
                    sold=Count('numbers', filter=Q(numbers__sold_to_user__isnull=False)),
                    available=Count('numbers', filter=Q(numbers__sold_to_user__isnull=True) & (Q(numbers__reserved_until__isnull=True) | Q(numbers__reserved_until__lte=now)))
                )
                .order_by('-sold')[:5]
                .values('pk', 'title', 'sold', 'available')
            )

            top_raffles = [
                {"raffle": r.get("title") or f"Rifa #{r.get('pk')}", "sold": r.get("sold", 0), "available": r.get("available", 0)}
                for r in top_raffles_qs
            ]

    except Exception as e:
        # Imprime o erro no console para debug local (substitua por logger em produção)
        print("[admin_dashboard_metrics] erro ao calcular métricas:", type(e).__name__, str(e))

    # ===== CONTAGEM COMPLETA DE RIFAS POR STATUS =====
    status_counts = {}
    try:
        if Raffle is not None:
            status_qs = (
                Raffle.objects
                .values("status")
                .annotate(total=Count("id"))
            )
            for item in status_qs:
                raw = (item.get("status") or "").strip().lower()
                status_counts[raw] = item.get("total", 0)
    except Exception as e:
        print("[admin_dashboard_metrics] erro ao agregar status:", type(e).__name__, e)

    # Normaliza algumas chaves conhecidas
    raffles_status = {
        "ativa": status_counts.get("ativa", status_counts.get("active", 0)),
        "sorteada": status_counts.get("sorteada", status_counts.get("drawn", 0)),
        "cancelada": status_counts.get("cancelada", status_counts.get("cancelled", 0)),
        "encerrada": status_counts.get("encerrada", status_counts.get("closed", 0)),
        "pendente": status_counts.get("pendente", status_counts.get("pending", 0)),
        "raw": status_counts,
    }

    # Mantemos campos no formato esperado pelo JS que você já tem:
    data = {
        "raffles": {
            "open": raffles_open,
            "closed": raffles_closed,
            "status_counts": raffles_status,
        },
        "tickets": {
            "em_aberto": tickets_available,
            "a_venda": tickets_available,
            "em_caixa": tickets_in_box,
            "vendidos": tickets_sold,
            "available": tickets_available,
            "reserved": tickets_reserved,
            "in_box": tickets_in_box,
            "sold": tickets_sold,
        },
        "top_sellers": top_sellers,
        "top_raffles": top_raffles,
        "now": now.isoformat(),
    }
    return JsonResponse(data, safe=True)
