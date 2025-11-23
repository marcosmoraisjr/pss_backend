# app_raffles/views.py
from rest_framework import viewsets, permissions, status
from rest_framework.authentication import BasicAuthentication
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema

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
    authentication_classes = [BasicAuthentication]      # <- garante 401 para requests sem credenciais
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = RaffleNumberSerializer
    pagination_class = None

    @swagger_auto_schema(tags=["Bilhetes"],
                         operation_summary="Lista todos os bilhetes/números de rifa")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"],
                         operation_summary="Cria um novo bilhete/número de rifa")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"],
                         operation_summary="Detalha um bilhete/número de rifa específico")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"],
                         operation_summary="Atualiza completamente um bilhete/número de rifa")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"],
                         operation_summary="Atualiza parcialmente um bilhete/número de rifa")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"],
                         operation_summary="Exclui um bilhete/número de rifa")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class RaffleViewSet(viewsets.ModelViewSet):
    """
    Gestão de Rifas:
    - Listar/Detalhar/CRUD
    - Ação extra: gerar números
    - Endpoint adicional: /rifas/metrics/ e /raffles/list-nearest/
    """
    queryset = Raffle.objects.all().select_related("created_by")
    authentication_classes = [BasicAuthentication]      # <- garante 401 para requests sem credenciais
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return RaffleWriteSerializer
        return RaffleReadSerializer

    # CRUD tags
    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Lista todas as rifas cadastradas")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Cria uma nova rifa")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Detalha uma rifa específica")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Atualiza completamente uma rifa")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Atualiza parcialmente uma rifa")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Exclui uma rifa")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    # Action para gerar números
    @action(detail=True, methods=["post"], url_path="generate_numbers", url_name="generate_numbers")
    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Gera os números/bilhetes para a rifa")
    def generate_numbers(self, request, pk=None):
        raffle = self.get_object()
        if raffle.status == Raffle.Status.CANCELADA:
            return Response({"mensagem": "Rifa cancelada: geração de números ignorada.", "total": 0})
        with transaction.atomic():
            total = raffle.generate_numbers_by_digits()
        return Response({"mensagem": f"{total} bilhetes gerados com sucesso.", "total": total})

    # Action compatível com muitos testes/consumidores: list-nearest
    @action(detail=False, methods=["get"], url_path="list-nearest", url_name="list-nearest")
    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Lista as rifas ativas mais próximas da data de sorteio")
    def list_nearest(self, request):
        """
        Retorna rifas 'mais próximas' — rifas ativas ordenadas por end_date asc.
        Responde: {"nearest_raffles": [...serialized raffles...]}
        """
        now = timezone.now()
        try:
            limit = int(request.query_params.get("limit", 10))
        except Exception:
            limit = 10

        qs = Raffle.objects.filter(status=Raffle.Status.ATIVA, end_date__gte=now).order_by("end_date", "id")[:limit]
        serializer = self.get_serializer(qs, many=True)
        return Response({"nearest_raffles": serializer.data}, status=status.HTTP_200_OK)

    # metrics action (dashboard)
    @action(detail=False, methods=["get"], url_path="metrics", url_name="metrics")
    @swagger_auto_schema(tags=["Rifas"],
                         operation_summary="Retorna métricas de status e as rifas mais próximas para o dashboard")
    def metrics(self, request):
        """
        Retorna métricas para o dashboard:
        - counts: contagens por status (compatibilidade)
        - raffles.status_counts: contagens por status (payload que o front espera)
        - nearest_raffles: lista das próximas N rifas ordenadas por end_date,
          cada item contém status_display, draw_date_pt/iso/ts e contagens numéricas normalizadas.
        """
        try:
            now = timezone.now()
            counts = {
                "active": Raffle.objects.filter(status=Raffle.Status.ATIVA).count(),
                "drawn": Raffle.objects.filter(status=Raffle.Status.SORTEADA).count(),
                "closed": Raffle.objects.filter(status=Raffle.Status.ENCERRADA).count(),
                "cancelled": Raffle.objects.filter(status=Raffle.Status.CANCELADA).count(),
            }
            counts["total"] = sum(counts.values())

            # compatibilidade: também expondo em pt-br keys (caso o frontend use)
            status_counts_pt = {
                "ativa": counts["active"],
                "sorteada": counts["drawn"],
                "encerrada": counts["closed"],
                "cancelada": counts["cancelled"],
                "total": counts["total"],
            }

            try:
                limit = int(request.query_params.get("limit", 5))
            except Exception:
                limit = 5
            status_filter = request.query_params.get("status", None)

            qs = Raffle.objects.all()

            if status_filter:
                sf = status_filter.strip().upper()
                qs = qs.filter(status=sf)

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

            qs_nearest = qs.order_by("end_date", "id")[:limit]

            nearest_list = []
            for r in qs_nearest:
                # draw date normalization (ISO, pt-BR formatted, timestamp ms)
                if getattr(r, "end_date", None):
                    try:
                        draw_date_iso = r.end_date.isoformat()
                        # usa timezone.localtime para respeitar TZ configurado
                        try:
                            draw_date_pt = timezone.localtime(r.end_date).strftime("%d/%m/%Y %H:%M")
                        except Exception:
                            draw_date_pt = r.end_date.strftime("%d/%m/%Y %H:%M")
                        draw_date_ts = int(r.end_date.timestamp() * 1000)
                    except Exception:
                        draw_date_iso = None
                        draw_date_pt = None
                        draw_date_ts = None
                else:
                    draw_date_iso = None
                    draw_date_pt = None
                    draw_date_ts = None

                nearest_list.append({
                    "id": getattr(r, "id", None),
                    "title": getattr(r, "title", "") or getattr(r, "name", "") or getattr(r, "nome", ""),
                    "status": r.status,
                    "status_display": (r.get_status_display() if hasattr(r, "get_status_display") else (str(getattr(r, "status", "")) or "")),
                    "draw_date_iso": draw_date_iso,
                    "draw_date_pt": draw_date_pt,
                    "draw_date_ts": draw_date_ts,
                    "sold": int(getattr(r, "sold_count", 0) or 0),
                    "available": int(getattr(r, "available_count", 0) or 0),
                    "total_numbers": int(getattr(r, "total_numbers", 0) or 0),
                })

            payload = {
                # compatibilidade antiga
                "counts": counts,
                # estrutura esperada pelo template/JS moderno
                "raffles": {
                    "status_counts": status_counts_pt,
                    "open": counts.get("active", 0),
                    "drawn": counts.get("drawn", 0),
                    "closed": counts.get("closed", 0),
                },
                "nearest_raffles": nearest_list,
            }
            return Response(payload, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": "Erro ao gerar métricas: " + str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=["post"], url_path="recalculate-totals", url_name="recalculate_totals",
            permission_classes=[permissions.IsAdminUser])
    @swagger_auto_schema(tags=["Rifas"],
                            operation_summary="Recalcular total_arrecadado (todas as rifas)")
    def recalculate_totals(self, request):
        from decimal import Decimal

        processed = 0
        errors = 0

        try:
            with transaction.atomic():
                for raffle in Raffle.objects.all().select_for_update():
                    try:
                        sold_count = raffle.numbers.filter(sold_to_user__isnull=False).count()
                        new_total = (Decimal(sold_count) * (raffle.ticket_price or Decimal("0.00"))).quantize(Decimal("0.01"))
                        if raffle.total_revenue != new_total:
                            raffle.total_revenue = new_total
                            raffle.save(update_fields=["total_revenue"])
                        processed += 1
                    except Exception:
                        errors += 1
                        continue
        except Exception as e:
            return Response({"detail": f"Erro ao executar transação: {e}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({"status": "ok", "processed": processed, "errors": errors}, status=status.HTTP_200_OK)