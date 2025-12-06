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
from app_orders.models import Order

from .metrics_service import (
    count_raffles_by_status,
    count_tickets_by_status,
    count_raffles_with_sales,
    total_amount_paid,
    count_orders_by_payment_method,
    count_orders_by_raffle,
    total_paid_by_raffle,
    total_gateway_fees,
    total_seller_commission,
    average_ticket_sale_by_raffle,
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

    @swagger_auto_schema(
        operation_id="getRafflesWithSalesCount",
        operation_summary="Quantidade de rifas com vendas",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"count": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            )
        },
    )
    @action(detail=False, methods=["get"], url_path="raffles-with-sales")
    def raffles_with_sales(self, request: Request) -> Response:
        return Response({"count": count_raffles_with_sales()})

    @swagger_auto_schema(
        operation_id="getRevenueTotal",
        operation_summary="Receita total",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Receita retornada com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"revenue": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            )
        },
    )
    @action(detail=False, methods=["get"], url_path="revenue-total")
    def revenue_total(self, request: Request) -> Response:
        return Response({"revenue": total_amount_paid()})

    @swagger_auto_schema(
        operation_id="getOrdersCountByPaymentMethod",
        operation_summary="Quantidade de pedidos por meio de pagamento",
        tags=["Métricas"],
        manual_parameters=[
            openapi.Parameter(
                name="method",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=True,
                description="Meio de pagamento.",
                enum=[choice[0] for choice in Order.PaymentMethod.choices],
            )
        ],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"method": openapi.Schema(type=openapi.TYPE_STRING), "count": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            ),
            400: openapi.Response(description="Meio inválido.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="orders-by-payment-method")
    def orders_by_payment_method(self, request: Request) -> Response:
        method_param: Optional[str] = request.query_params.get("method")
        allowed = [choice[0] for choice in Order.PaymentMethod.choices]
        if not method_param or method_param.lower() not in [m.lower() for m in allowed]:
            return Response({"detail": "Meio inválido."}, status=status.HTTP_400_BAD_REQUEST)
        count = count_orders_by_payment_method(method_param)
        return Response({"method": method_param, "count": count})

    @swagger_auto_schema(
        operation_id="getOrdersCountByRaffle",
        operation_summary="Quantidade de pedidos por rifa",
        tags=["Métricas"],
        manual_parameters=[
            openapi.Parameter(
                name="raffle_id",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=True,
                description="ID da rifa (UUID).",
            )
        ],
        responses={
            200: openapi.Response(
                description="Contagem retornada com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"raffle_id": openapi.Schema(type=openapi.TYPE_STRING), "count": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            ),
            400: openapi.Response(description="raffle_id ausente.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="orders-by-raffle")
    def orders_by_raffle(self, request: Request) -> Response:
        raffle_id: Optional[str] = request.query_params.get("raffle_id")
        if not raffle_id:
            return Response({"detail": "raffle_id ausente."}, status=status.HTTP_400_BAD_REQUEST)
        count = count_orders_by_raffle(raffle_id)
        return Response({"raffle_id": raffle_id, "count": count})

    @swagger_auto_schema(
        operation_id="getTotalPaidByRaffle",
        operation_summary="Receita total por rifa",
        tags=["Métricas"],
        manual_parameters=[
            openapi.Parameter(
                name="raffle_id",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=True,
                description="ID da rifa (UUID).",
            )
        ],
        responses={
            200: openapi.Response(
                description="Receita retornada com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"raffle_id": openapi.Schema(type=openapi.TYPE_STRING), "revenue": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            ),
            400: openapi.Response(description="raffle_id ausente.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="raffle-total-paid")
    def raffle_total_paid(self, request: Request) -> Response:
        raffle_id: Optional[str] = request.query_params.get("raffle_id")
        if not raffle_id:
            return Response({"detail": "raffle_id ausente."}, status=status.HTTP_400_BAD_REQUEST)
        total = total_paid_by_raffle(raffle_id)
        return Response({"raffle_id": raffle_id, "revenue": total})

    @swagger_auto_schema(
        operation_id="getTotalGatewayFees",
        operation_summary="Total de taxas de gateway",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Total retornado com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"gateway_fees": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            )
        },
    )
    @action(detail=False, methods=["get"], url_path="orders/total-gateway-fees")
    def orders_total_gateway_fees(self, request: Request) -> Response:
        return Response({"gateway_fees": total_gateway_fees()})

    @swagger_auto_schema(
        operation_id="getTotalSellerCommission",
        operation_summary="Total de comissões de vendedores",
        tags=["Métricas"],
        responses={
            200: openapi.Response(
                description="Total retornado com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"seller_commission": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            )
        },
    )
    @action(detail=False, methods=["get"], url_path="orders/total-seller-commission")
    def orders_total_seller_commission(self, request: Request) -> Response:
        return Response({"seller_commission": total_seller_commission()})

    @swagger_auto_schema(
        operation_id="getAverageTicketSaleByRaffle",
        operation_summary="Ticket médio por rifa",
        tags=["Métricas"],
        manual_parameters=[
            openapi.Parameter(
                name="raffle_id",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=True,
                description="ID da rifa (UUID).",
            )
        ],
        responses={
            200: openapi.Response(
                description="Média retornada com sucesso.",
                schema=openapi.Schema(type=openapi.TYPE_OBJECT, properties={"raffle_id": openapi.Schema(type=openapi.TYPE_STRING), "average_ticket_sale": openapi.Schema(type=openapi.TYPE_INTEGER)}),
            ),
            400: openapi.Response(description="raffle_id ausente.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="raffle-average-sale")
    def raffle_average_sale(self, request: Request) -> Response:
        raffle_id: Optional[str] = request.query_params.get("raffle_id")
        if not raffle_id:
            return Response({"detail": "raffle_id ausente."}, status=status.HTTP_400_BAD_REQUEST)
        avg = average_ticket_sale_by_raffle(raffle_id)
        return Response({"raffle_id": raffle_id, "average_ticket_sale": avg})
