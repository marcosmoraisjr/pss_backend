# app_core/views.py
from django.http import HttpResponse, HttpResponseNotFound
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import etag
from django.shortcuts import get_object_or_404, redirect
from django.templatetags.static import static
from django.urls import reverse
from .models import Profile
import hashlib


def _etag(request, user_id):
    """
    ETag do avatar por ID de usuário.
    """
    p = Profile.objects.filter(user_id=user_id).only("avatar_bytes").first()
    if not p or not p.avatar_bytes:
        return "no-avatar"
    return hashlib.md5(p.avatar_bytes).hexdigest()


@login_required
@etag(_etag)
def avatar(request, user_id: int):
    """
    Serve o avatar do usuário indicado por user_id.
    Usa ETag e cache para otimizar.
    """
    p = get_object_or_404(Profile, user_id=user_id)
    if not p.avatar_bytes:
        return HttpResponseNotFound("Sem avatar")
    ct = p.avatar_content_type or "application/octet-stream"
    resp = HttpResponse(p.avatar_bytes, content_type=ct)
    resp["Content-Disposition"] = f'inline; filename="{p.avatar_name or "avatar"}"'
    resp["Cache-Control"] = "max-age=3600, public"
    return resp


@login_required
def avatar_me(request):
    """
    Serve o avatar do usuário logado (/core/avatar/me/).
    Se não houver avatar, redireciona para uma imagem padrão em /static/.
    """
    prof = getattr(request.user, "profile", None)
    if prof and getattr(prof, "avatar_bytes", None):
        ct = prof.avatar_content_type or "application/octet-stream"
        resp = HttpResponse(prof.avatar_bytes, content_type=ct)
        resp["Content-Disposition"] = f'inline; filename="{prof.avatar_name or "avatar"}"'
        resp["Cache-Control"] = "max-age=3600, public"
        # ETag simples para o "me"
        try:
            resp["ETag"] = hashlib.md5(prof.avatar_bytes).hexdigest()
        except Exception:
            pass
        return resp
    return redirect(static("img/default_avatar.png"))


def user_avatar_url(user):
    """
    Callable usado pelo Jazzmin (JAZZMIN_SETTINGS['user_avatar']).
    Retorna uma URL string:
      - Com avatar => /core/avatar/me/
      - Sem avatar => PNG padrão estático.
    """
    try:
        prof = getattr(user, "profile", None)
        if prof and getattr(prof, "avatar_bytes", None):
            return reverse("core-avatar-me")
    except Exception:
        pass
    return static("img/default_avatar.png")
