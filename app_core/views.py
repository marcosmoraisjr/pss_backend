# app_core/views.py
# Removidas: _default_avatar_path, _default_avatar_response, _etag, avatar, avatar_me, user_avatar_url
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q

# Importações de funções/modelos externos mantidas apenas para admin_dashboard_metrics
from app_raffles.models import Raffle, RaffleNumber
from django.conf import settings
from django.urls import reverse # Mantida se for usada em outras funções do app_core


def user_avatar_url(user):
    """
    Callable usado pelo Jazzmin (JAZZMIN_SETTINGS['user_avatar']).
    Retorna SEMPRE a URL /users/avatar/me/ (nova localização).
    """
    # ATUALIZAÇÃO: Aponta para a nova localização da rota em app_users
    # Certifique-se que o namespace 'users-avatar-me' ou similar esteja configurado.
    # Assumindo que a nova rota terá o nome 'users-avatar-me' no novo app_users.urls
    return reverse("users-avatar-me")


@staff_member_required
def admin_dashboard_metrics(request):
    """
    Retorna métricas para os gráficos do dashboard do Admin.
    """
    # Rifas por status
    status_counts = dict(
        Raffle.objects.values_list("status")
        .annotate(total=Count("id"))
        .values_list("status", "total")
    )

    # Normaliza chaves que não existirem ainda (zero)
    from app_raffles.models import Raffle as R
    for key in [R.Status.ATIVA, R.Status.ENCERRADA, R.Status.SORTEADA, R.Status.CANCELADA]:
        status_counts.setdefault(key, 0)

    # Bilhetes (apenas rifas ativas)
    now = timezone.now()
    active_numbers = RaffleNumber.objects.filter(raffle__status=R.Status.ATIVA)

    tickets_free = active_numbers.filter(
        sold_to_user__isnull=True
    ).filter(Q(reserved_until__isnull=True) | Q(reserved_until__lte=now)).count()

    tickets_reserved = active_numbers.filter(
        sold_to_user__isnull=True, reserved_until__gt=now
    ).count()

    tickets_sold = active_numbers.filter(sold_to_user__isnull=False).count()

    # Bilhetes por rifa (TOP 5 rifas ativas por total de números)
    per_raffle = (
        Raffle.objects.filter(status=R.Status.ATIVA)
        .annotate(
            total_nums=Count("numbers"),
            free_nums=Count("numbers", filter=Q(
                numbers__sold_to_user__isnull=True
            ) & (Q(numbers__reserved_until__isnull=True) | Q(numbers__reserved_until__lte=now)) ),
            reserved_nums=Count("numbers", filter=Q(
                numbers__sold_to_user__isnull=True, numbers__reserved_until__gt=now
            )),
            sold_nums=Count("numbers", filter=Q(numbers__sold_to_user__isnull=False)),
        )
        .order_by("-total_nums")[:5]
        .values("id", "title", "total_nums", "free_nums", "reserved_nums", "sold_nums")
    )

    data = {
        "raffles_by_status": {
            "ATIVA": status_counts[R.Status.ATIVA],
            "ENCERRADA": status_counts[R.Status.ENCERRADA],
            "SORTEADA": status_counts[R.Status.SORTEADA],
            "CANCELADA": status_counts[R.Status.CANCELADA],
        },
        "tickets_active_raffles": {
            "livres": tickets_free,
            "no_carrinho": tickets_reserved,
            "vendidos": tickets_sold,
        },
        "tickets_by_raffle_top5": list(per_raffle),
    }
    return JsonResponse(data)