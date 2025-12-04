# app_metrics/views.py
from typing import Optional
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from app_core.errors.serializer import ErrorResponseSerializer
from app_raffles.models import Raffle
from app_raffles.models.raffle_tickets_model import RaffleTicket
from .metrics_service import (
    count_raffles_by_status,
    count_tickets_by_status,
)


class MetricsViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="getRafflesCountByStatus",
        operation_summary="Quantidade de rifas por status",
        tags=["Métricas"],
        manual_parameters=[
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=True,
                description="Status da rifa.",
                enum=[choice[0] for choice in Raffle.Status.choices],
            )
        ],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "status": openapi.Schema(type=openapi.TYPE_STRING),
                        "count": openapi.Schema(type=openapi.TYPE_INTEGER),
                    },
                ),
            ),
            400: openapi.Response(description="Status inválido.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="raffles-by-status")
    def raffles_by_status(self, request: Request) -> Response:
        status_param: Optional[str] = request.query_params.get("status")
        allowed = [choice[0] for choice in Raffle.Status.choices]
        if not status_param or status_param.lower() not in [s.lower() for s in allowed]:
            return Response({"detail": "Status inválido."}, status=status.HTTP_400_BAD_REQUEST)
        count = count_raffles_by_status(status_param)
        return Response({"status": status_param, "count": count})

    @swagger_auto_schema(
        operation_id="getTicketsCountByStatus",
        operation_summary="Quantidade de bilhetes por status",
        tags=["Métricas"],
        manual_parameters=[
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=True,
                description="Status do bilhete.",
                enum=[choice[0] for choice in RaffleTicket.Status.choices],
            )
        ],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "status": openapi.Schema(type=openapi.TYPE_STRING),
                        "count": openapi.Schema(type=openapi.TYPE_INTEGER),
                    },
                ),
            ),
            400: openapi.Response(description="Status inválido.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="tickets-by-status")
    def tickets_by_status(self, request: Request) -> Response:
        status_param: Optional[str] = request.query_params.get("status")
        allowed = [choice[0] for choice in RaffleTicket.Status.choices]
        if not status_param or status_param.lower() not in [s.lower() for s in allowed]:
            return Response({"detail": "Status inválido."}, status=status.HTTP_400_BAD_REQUEST)
        count = count_tickets_by_status(status_param)
        return Response({"status": status_param, "count": count})
