# pss/views.py
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

@login_required
def dashboard(request):
    return HttpResponse(f"Bem-vindo, {request.user.username}! (Painel de Controle)")