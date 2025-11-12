# app_core/views.py
from django.http import HttpResponse, HttpResponseNotFound, FileResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import etag
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.conf import settings
from .models import Profile
import hashlib, os

from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q

from app_raffles.models import Raffle, RaffleNumber  # usa seus modelos

# --- util: caminho e resposta do fallback ---
def _default_avatar_path() -> str:
    return os.path.join(settings.BASE_DIR, "static", "img", "default_avatar.png")

def _default_avatar_response():
    path = _default_avatar_path()
    if os.path.exists(path):
        # retorna 200 OK com o arquivo estático (sem redirect)
        return FileResponse(open(path, "rb"), content_type="image/png")
    return HttpResponseNotFound("default_avatar.png não encontrado.")


def _etag(request, user_id):
    """
    ETag do avatar por ID de usuário:
      - se houver bytes no banco, hash dos bytes
      - caso contrário, uma ETag estável para o fallback
    """
    p = Profile.objects.filter(user_id=user_id).only("avatar_bytes").first()
    if not p or not p.avatar_bytes:
        return "default-avatar"
    return hashlib.md5(p.avatar_bytes).hexdigest()


@login_required
@etag(_etag)
def avatar(request, user_id: int):
    """
    Serve o avatar do usuário indicado por user_id.
    Se não houver perfil/imagem, serve o default_avatar.png (200 OK).
    """
    p = Profile.objects.filter(user_id=user_id).first()
    if not p or not p.avatar_bytes:
        return _default_avatar_response()

    ct = p.avatar_content_type or "application/octet-stream"
    resp = HttpResponse(p.avatar_bytes, content_type=ct)
    resp["Content-Disposition"] = f'inline; filename="{p.avatar_name or "avatar"}"'
    resp["Cache-Control"] = "max-age=3600, public"
    return resp


@login_required
def avatar_me(request):
    """
    Serve o avatar do usuário logado (/core/avatar/me/).
    Se não houver avatar, serve diretamente o default_avatar.png (200 OK).
    """
    prof = getattr(request.user, "profile", None)
    if prof and getattr(prof, "avatar_bytes", None):
        ct = prof.avatar_content_type or "application/octet-stream"
        resp = HttpResponse(prof.avatar_bytes, content_type=ct)
        resp["Content-Disposition"] = f'inline; filename="{prof.avatar_name or "avatar"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        try:
            resp["ETag"] = hashlib.md5(prof.avatar_bytes).hexdigest()
        except Exception:
            pass
        return resp

    return _default_avatar_response()


def user_avatar_url(user):
    """
    Callable usado pelo Jazzmin (JAZZMIN_SETTINGS['user_avatar']).
    Retorna SEMPRE a URL /core/avatar/me/; a view decide entre avatar real ou fallback.
    """
    return reverse("core-avatar-me")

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