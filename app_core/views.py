from django.http import HttpResponse, HttpResponseNotFound
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import etag
from django.shortcuts import get_object_or_404
from .models import Profile
import hashlib

def _etag(request, user_id):
    p = Profile.objects.filter(user_id=user_id).only("avatar_bytes").first()
    if not p or not p.avatar_bytes:
        return "no-avatar"
    return hashlib.md5(p.avatar_bytes).hexdigest()

@login_required
@etag(_etag)
def avatar(request, user_id: int):
    p = get_object_or_404(Profile, user_id=user_id)
    if not p.avatar_bytes:
        return HttpResponseNotFound("Sem avatar")
    ct = p.avatar_content_type or "application/octet-stream"
    resp = HttpResponse(p.avatar_bytes, content_type=ct)
    resp["Content-Disposition"] = f'inline; filename="{p.avatar_name or "avatar"}"'
    resp["Cache-Control"] = "max-age=3600, public"
    return resp
