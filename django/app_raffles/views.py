# app_raffles/views.py
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from drf_yasg.utils import swagger_auto_schema # Importar drf-yasg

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

    # Aplicando a tag "Bilhetes" a todos os métodos padrão
    @swagger_auto_schema(tags=["Bilhetes"])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Bilhetes"])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    # Exemplo: endpoint custom para marcar número como vendido
    # @action(detail=True, methods=['post'])
    # @swagger_auto_schema(tags=['Bilhetes']) # Aplicando a tag "Bilhetes" ao método customizado
    # def sell(self, request, pk=None):
    #       numero = self.get_object()
    #       # implementar lógica de venda
    #       return Response({'detail': 'implement sell logic'}, status=200)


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

    # Aplicando a tag "Rifas" a todos os métodos padrão:
    @swagger_auto_schema(tags=["Rifas"])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"])
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"])
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"])
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Rifas"])
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    # Aplicando a tag "Rifas" ao método action generate_numbers
    @action(detail=True, methods=["post"], url_path="generate_numbers", url_name="generate_numbers")
    @swagger_auto_schema(tags=["Rifas"])
    def generate_numbers(self, request, pk=None):
        raffle = self.get_object()
        if raffle.status == Raffle.Status.CANCELADA:
            return Response({"mensagem": "Rifa cancelada: geração de números ignorada.", "total": 0})
        with transaction.atomic():
            total = raffle.generate_numbers_by_digits()
        return Response({"mensagem": f"{total} bilhetes gerados com sucesso.", "total": total})

    # Aplicando a tag "Rifas" ao método action metrics
    @action(detail=False, methods=["get"], url_path="metrics", url_name="metrics")
    @swagger_auto_schema(tags=["Rifas"])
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
                "nearest_raffles": nearest_list,
            }
            return Response(payload, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": "Erro ao gerar métricas: " + str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    # ------------------------------------------------------------
    # ADIÇÃO: action para recalcular total_revenue de todas as rifas
    # ------------------------------------------------------------
    @action(detail=False, methods=["post"], url_path="recalculate-totals", url_name="recalculate_totals",
            permission_classes=[permissions.IsAdminUser])
    @swagger_auto_schema(tags=["Rifas"], operation_summary="Recalcular total_arrecadado (todas as rifas)")
    def recalculate_totals(self, request):
        """
        Recalcula o campo `total_revenue` para todas as rifas, com proteção por transação.
        Somente usuários administradores (IsAdminUser) podem executar.
        Retorna JSON com contagem de rifas processadas e possíveis erros.
        Rota: POST .../rifas/recalculate-totals/
        """
        from decimal import Decimal

        processed = 0
        errors = 0

        try:
            with transaction.atomic():
                # escolhe rifas e faz select_for_update para evitar races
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

        
        