# app_raffles/views.py
from django.db import transaction, models
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.pagination import PageNumberPagination
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Raffle, RaffleNumber
from .serializers import (
    RaffleWriteSerializer,
    RaffleReadSerializer,
    RaffleNumberSerializer,
)


class IsAdminOrReadOnly(permissions.BasePermission):
    """Leitura liberada; escrita apenas para usuários staff."""
    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return bool(request.user and request.user.is_staff)


# ---------- Hello endpoint ----------
@swagger_auto_schema(method="get", responses={200: openapi.Response("OK")})
@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def hello(request):
    return Response({"message": "Hello, world!"})


class _NumbersPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 1000


def _prefix_to_range(prefix: str, digits_total: int):
    """
    Converte um prefixo (ex.: '12') no intervalo numérico correspondente,
    respeitando a largura total de dígitos da rifa (ex.: 5 -> 12000..12999).
    """
    if not prefix or not prefix.isdigit():
        return None
    if len(prefix) > digits_total:
        return None
    base = int(prefix)
    missing = digits_total - len(prefix)
    start = base * (10 ** missing)
    end = start + (10 ** missing) - 1
    return start, end


# ---------- Raffle ----------
class RaffleViewSet(viewsets.ModelViewSet):
    """
    - GET list/retrieve: usa RaffleReadSerializer
    - POST create: aceita 'digits' OU 'number_min'/'number_max'
    """
    queryset = Raffle.objects.all().order_by("-created_at")
    permission_classes = [IsAdminOrReadOnly]

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return RaffleWriteSerializer
        return RaffleReadSerializer

    @swagger_auto_schema(
        request_body=RaffleWriteSerializer,
        responses={
            201: openapi.Response(
                "Rifa criada",
                RaffleReadSerializer,
                examples={
                    "application/json": {
                        "id": 1,
                        "lottery": None,
                        "title": "Rifa 5 dígitos",
                        "description": "0..99999",
                        "status": "ACTIVE",
                        "number_min": 0,
                        "number_max": 99999,
                        "ticket_price_cents": 500,
                        "max_tickets_per_user": 3,
                        "created_at": "2025-11-05T14:10:00Z",
                        "updated_at": "2025-11-05T14:10:00Z",
                        "generated_numbers": 100000
                    }
                },
            ),
            400: "Erro de validação",
            403: "Proibido",
        },
        examples={
            "application/json": {
                # Exemplo de criação por dígitos
                "title": "Rifa 5 dígitos",
                "description": "0..99999",
                "status": "ACTIVE",
                "ticket_price_cents": 500,
                "max_tickets_per_user": 3,
                "digits": 5
            }
        },
    )
    def create(self, request, *args, **kwargs):
        """
        Cria a rifa e gera números:
          - Se 'digits' for informado (1..9): gera 0..(10^digits-1) sem duplicidade.
          - Caso contrário: usa a faixa number_min..number_max.
        Retorna a rifa com 'generated_numbers'.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        digits = serializer.validated_data.pop("digits", None)

        with transaction.atomic():
            raffle = serializer.save()
            if digits is not None:
                generated = raffle.generate_numbers_by_digits(digits)
            else:
                generated = raffle.generate_numbers()

        out = RaffleReadSerializer(raffle).data
        out["generated_numbers"] = generated
        headers = self.get_success_headers(out)
        return Response(out, status=status.HTTP_201_CREATED, headers=headers)

    # ------- Action: gerar por dígitos em rifa existente -------
    @swagger_auto_schema(
        method="post",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=["digits"],
            properties={
                "digits": openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    description="Quantidade de dígitos (1..9)",
                    minimum=1,
                    maximum=9,
                    example=5,
                )
            },
            example={"digits": 5},
        ),
        responses={
            200: openapi.Response(
                "Números gerados",
                RaffleReadSerializer,
                examples={
                    "application/json": {
                        "id": 1,
                        "title": "Rifa 5 dígitos",
                        "generated_numbers": 100000,
                        "digits": 5,
                        "total_possible": 100000
                    }
                },
            ),
            400: "Erro de validação",
            403: "Proibido",
            404: "Não encontrado",
        },
    )
    @action(detail=True, methods=["post"], url_path="generate-by-digits")
    def generate_by_digits(self, request, pk=None):
        """
        Gera todos os números possíveis com 'digits' dígitos para a rifa informada.
        Idempotente e sem duplicidade por UniqueConstraint.
        """
        raffle = self.get_object()
        try:
            digits = int(request.data.get("digits", None))
        except (TypeError, ValueError):
            return Response(
                {"detail": "O campo 'digits' é obrigatório e deve ser inteiro."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                generated = raffle.generate_numbers_by_digits(digits)
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        out = RaffleReadSerializer(raffle).data
        out["generated_numbers"] = generated
        out["digits"] = digits
        out["total_possible"] = 10 ** digits if 1 <= digits <= 9 else None
        return Response(out, status=status.HTTP_200_OK)

    # ------- Listar números (paginado + filtros) -------
    @swagger_auto_schema(
        method="get",
        manual_parameters=[
            openapi.Parameter("page", openapi.IN_QUERY, type=openapi.TYPE_INTEGER, description="Página (1..N)", example=1),
            openapi.Parameter("page_size", openapi.IN_QUERY, type=openapi.TYPE_INTEGER, description="Itens por página (1..1000)", example=100),
            openapi.Parameter("ordering", openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              description="Ordenação: number_value ou -number_value", example="-number_value"),
            openapi.Parameter("sold", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN,
                              description="true: vendidos; false: não-vendidos", example=False),
            openapi.Parameter("reserved", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN,
                              description="true: reservados agora; false: não-reservados", example=False),
            openapi.Parameter("min_value", openapi.IN_QUERY, type=openapi.TYPE_INTEGER,
                              description="Valor mínimo", example=1000),
            openapi.Parameter("max_value", openapi.IN_QUERY, type=openapi.TYPE_INTEGER,
                              description="Valor máximo", example=1999),
            openapi.Parameter("prefix", openapi.IN_QUERY, type=openapi.TYPE_STRING,
                              description="Prefixo (ex.: 000, 12, 9)", example="000"),
        ],
        responses={
            200: openapi.Response(
                "Lista paginada de números",
                RaffleNumberSerializer,
                examples={
                    "application/json": {
                        "count": 1000,
                        "next": "http://127.0.0.1:8000/api/v1/raffles/1/numbers/?page=2&page_size=100",
                        "previous": None,
                        "results": [
                            {"id": 1, "raffle": 1, "number_value": 0, "reserved_until": None, "sold_to_user": None},
                            {"id": 2, "raffle": 1, "number_value": 1, "reserved_until": None, "sold_to_user": None}
                        ]
                    }
                },
            )
        },
    )
    @action(detail=True, methods=["get"], url_path="numbers", permission_classes=[permissions.AllowAny])
    def numbers(self, request, pk=None):
        """
        Lista os números gerados da rifa com filtros:
        - sold=true|false
        - reserved=true|false (reserved_until > agora)
        - min_value / max_value
        - prefix (converte para faixa numérica de acordo com a largura total de dígitos)
        - ordering=number_value|-number_value
        """
        raffle = self.get_object()
        qs = RaffleNumber.objects.filter(raffle=raffle)
        now = timezone.now()

        # sold filter
        sold = request.query_params.get("sold")
        if sold is not None:
            val = str(sold).lower()
            if val in ("true", "1", "yes"):
                qs = qs.exclude(sold_to_user__isnull=True)
            elif val in ("false", "0", "no"):
                qs = qs.filter(sold_to_user__isnull=True)

        # reserved filter (agora)
        reserved = request.query_params.get("reserved")
        if reserved is not None:
            val = str(reserved).lower()
            if val in ("true", "1", "yes"):
                qs = qs.filter(reserved_until__gt=now)
            elif val in ("false", "0", "no"):
                qs = qs.filter(models.Q(reserved_until__isnull=True) | models.Q(reserved_until__lte=now))

        # min/max range
        min_value = request.query_params.get("min_value")
        max_value = request.query_params.get("max_value")
        if min_value is not None:
            try:
                qs = qs.filter(number_value__gte=int(min_value))
            except ValueError:
                pass
        if max_value is not None:
            try:
                qs = qs.filter(number_value__lte=int(max_value))
            except ValueError:
                pass

        # prefix -> range
        prefix = request.query_params.get("prefix")
        if prefix:
            digits_total = len(str(raffle.number_max))
            rng = _prefix_to_range(prefix, digits_total)
            if rng:
                start, end = rng
                qs = qs.filter(number_value__gte=start, number_value__lte=end)

        # ordering
        ordering = request.query_params.get("ordering") or "number_value"
        if ordering not in ("number_value", "-number_value"):
            ordering = "number_value"
        qs = qs.order_by(ordering, "id")

        # paginação
        paginator = _NumbersPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = RaffleNumberSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
