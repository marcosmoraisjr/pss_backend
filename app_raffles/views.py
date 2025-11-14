# app_raffles/views.py  — substitua/atualize RaffleViewSet com este código

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
# app_raffles/views.py  (adicionar no final do arquivo)
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import FileResponse, HttpResponseRedirect, Http404
from django.shortcuts import get_object_or_404
from django.core.files.storage import default_storage
import os

from .models import Raffle, RaffleNumber
from .serializers import (
    RaffleWriteSerializer,
    RaffleReadSerializer,
    RaffleNumberSerializer,
)

class RaffleNumberViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gerenciar RaffleNumber (números/bilhetes).
    Fornece list/create/update/delete padrão da API.
    """
    queryset = RaffleNumber.objects.all().select_related('raffle', 'sold_to_user')
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = RaffleNumberSerializer

    # Exemplo: endpoint custom para marcar número como vendido
    # @action(detail=True, methods=['post'])
    # def sell(self, request, pk=None):
    #     numero = self.get_object()
    #     # implementar lógica de venda
    #     return Response({'detail': 'implement sell logic'}, status=200)


class RaffleViewSet(viewsets.ModelViewSet):
    """
    Gestão de Rifas:
    - Listar/Detalhar/CRUD
    - Ação extra: gerar números
    - Endpoint adicional: /rifas/metrics/ -> contagens e nearest_raffles
    """
    queryset = Raffle.objects.all().select_related("created_by")
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return RaffleWriteSerializer
        return RaffleReadSerializer

    @action(detail=True, methods=["post"], url_path="gerar-numeros", url_name="gerar_numeros")
    def generate_numbers(self, request, pk=None):
        raffle = self.get_object()
        if raffle.status == Raffle.Status.CANCELADA:
            return Response({"mensagem": "Rifa cancelada: geração de números ignorada.", "total": 0})
        with transaction.atomic():
            total = raffle.generate_numbers_by_digits()
        return Response({"mensagem": f"{total} bilhetes gerados com sucesso.", "total": total})

    @action(detail=False, methods=["get"], url_path="metrics", url_name="metrics")
    def metrics(self, request):
        """
        Retorna métricas para o dashboard:
        - counts: contagens por status (active, drawn, closed, cancelled, total)
        - nearest_raffles: lista das próximas N rifas ordenadas por end_date (draw date)
          cada item traz: id, title, status, draw_date, sold, available
        Query params:
          - limit (int): quantas nearest_raffles retornar (default 5)
          - status (str): filtrar nearest_raffles por status (opcional, ex: ACTIVE or DRAWN)
        Rota (quando app incluído): /.../rifas/metrics/
        """
        try:
            now = timezone.now()
            # contadores por status (usa os TextChoices definidos no model)
            counts = {
                "active": Raffle.objects.filter(status=Raffle.Status.ATIVA).count(),
                "drawn": Raffle.objects.filter(status=Raffle.Status.SORTEADA).count(),
                "closed": Raffle.objects.filter(status=Raffle.Status.ENCERRADA).count(),
                "cancelled": Raffle.objects.filter(status=Raffle.Status.CANCELADA).count(),
            }
            counts["total"] = sum(counts.values())

            # parâmetros
            try:
                limit = int(request.query_params.get("limit", 5))
            except Exception:
                limit = 5
            status_filter = request.query_params.get("status", None)

            # base queryset com anotações úteis
            qs = Raffle.objects.all()

            # filtrar por status se pedido (aceita códigos em uppercase e também labels)
            if status_filter:
                sf = status_filter.strip().upper()
                # suporta códigos definidos nas TextChoices (ex: "DRAWN" / "ACTIVE")
                qs = qs.filter(status=sf)

            # Anotar counts de números: total_numbers, sold_count, available_count
            # available_count = números não vendidos e não reservados (ou reserva expirada)
            qs = qs.annotate(
                total_numbers=Count("numbers", distinct=False),
                sold_count=Count("numbers", filter=Q(numbers__sold_to_user__isnull=False)),
                available_count=Count(
                    "numbers",
                    filter=Q(numbers__sold_to_user__isnull=True) & (
                        Q(numbers__reserved_until__isnull=True) | Q(numbers__reserved_until__lte=now)
                    )
                ),
            )

            # ordenar por end_date (próximo ao sorteio) e limitar
            qs_nearest = qs.order_by("end_date")[:limit]

            # construir lista serializável com os campos esperados pelo frontend
            nearest_list = []
            for r in qs_nearest:
                nearest_list.append({
                    "id": r.id,
                    "title": getattr(r, "title", ""),
                    "status": r.status,
                    "status_display": r.get_status_display() if hasattr(r, "get_status_display") else r.status,
                    "draw_date": r.end_date.isoformat() if r.end_date else None,
                    "sold": int(getattr(r, "sold_count", 0) or 0),
                    "available": int(getattr(r, "available_count", 0) or 0),
                    "total_numbers": int(getattr(r, "total_numbers", 0) or 0),
                })

            payload = {
                "counts": counts,
                "nearest_raffles": nearest_list,
            }
            return Response(payload, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": "Erro ao gerar métricas: " + str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def core_avatar(request, user_id):
    """
    Rota pública que retorna (ou redireciona para) o avatar do usuário.
    Procura por campos comuns no model de usuário e tenta:
      - se for URL absoluta -> redireciona (HttpResponseRedirect)
      - se for File/Image no storage -> retorna FileResponse
      - senão -> redireciona para avatar default estático
    """
    User = get_user_model()
    user = get_object_or_404(User, pk=user_id)

    # nomes comuns usados para avatar no modelo de usuário
    candidate_fields = [
        "avatar",
        "avatar_url",
        "image",
        "photo",
        "picture",
        "profile_image",
        "profile_photo",
    ]

    for field in candidate_fields:
        if not hasattr(user, field):
            continue
        val = getattr(user, field)
        if not val:
            continue

        # se o campo for um FieldFile (ImageField/FileField)
        if hasattr(val, "url"):
            try:
                url = val.url
            except Exception:
                url = None
        else:
            # pode ser uma string (URL salva como CharField/URLField)
            url = str(val).strip() if isinstance(val, (str,)) else None

        if not url:
            continue

        # se for URL absoluta, redireciona para ela (CDN, S3, etc.)
        if url.startswith("http://") or url.startswith("https://"):
            return HttpResponseRedirect(url)

        # caso contrário, tentamos servir do storage local
        # val.path funciona quando é FieldFile e há filesystem storage
        file_path = None
        try:
            if hasattr(val, "path"):
                file_path = val.path
            else:
                # tenta resolver via default_storage (pode falhar em alguns storages)
                if hasattr(default_storage, "path"):
                    file_path = default_storage.path(url)
                else:
                    file_path = os.path.join(getattr(settings, "MEDIA_ROOT", ""), url.lstrip("/"))
        except Exception:
            file_path = None

        if file_path and os.path.exists(file_path):
            return FileResponse(open(file_path, "rb"))

    # fallback: avatar padrão estático (ajuste se necessário)
    default_static = "/static/vendor/adminlte/img/user2-160x160.jpg"
    return HttpResponseRedirect(default_static)