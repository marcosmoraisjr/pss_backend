from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .metrics_service import (
    count_active_raffles,
    count_finished_raffles,
    count_canceled_raffles,
    count_draft_raffles,
)


class MetricsViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="getActiveRafflesCount",
        operation_summary="Quantidade de rifas ativas",
        operation_description="Retorna o número total de rifas com status `active`.",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={"active_raffles": openapi.Schema(type=openapi.TYPE_INTEGER)},
                ),
            ),
        },
    )
    @action(detail=False, methods=["get"], url_path="active-raffles")
    def active_raffles(self, request):
        return Response({"active_raffles": count_active_raffles()})

    @swagger_auto_schema(
        operation_id="getFinishedRafflesCount",
        operation_summary="Quantidade de rifas sorteadas",
        operation_description="Retorna o número total de rifas com status `finished`.",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={"finished_raffles": openapi.Schema(type=openapi.TYPE_INTEGER)},
                ),
            ),
        },
    )
    @action(detail=False, methods=["get"], url_path="finished-raffles")
    def finished_raffles(self, request):
        return Response({"finished_raffles": count_finished_raffles()})

    @swagger_auto_schema(
        operation_id="getCanceledRafflesCount",
        operation_summary="Quantidade de rifas canceladas",
        operation_description="Retorna o número total de rifas com status `canceled`.",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={"canceled_raffles": openapi.Schema(type=openapi.TYPE_INTEGER)},
                ),
            ),
        },
    )
    @action(detail=False, methods=["get"], url_path="canceled-raffles")
    def canceled_raffles(self, request):
        return Response({"canceled_raffles": count_canceled_raffles()})

    @swagger_auto_schema(
        operation_id="getDraftRafflesCount",
        operation_summary="Quantidade de rifas em rascunho",
        operation_description="Retorna o número total de rifas com status `draft`.",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={"draft_raffles": openapi.Schema(type=openapi.TYPE_INTEGER)},
                ),
            ),
        },
    )
    @action(detail=False, methods=["get"], url_path="draft-raffles")
    def draft_raffles(self, request):
        return Response({"draft_raffles": count_draft_raffles()})
