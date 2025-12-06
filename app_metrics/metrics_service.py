# app_metrics/metrics_service.py
from typing import Optional

from django.db.models import Sum, Avg
from django.db.models.functions import Coalesce

from app_raffles.models import Raffle
from app_raffles.models.raffle_tickets_model import RaffleTicket
from app_orders.models import Order


def count_active_raffles() -> int:
    return Raffle.objects.filter(status__iexact="active").count()


def count_finished_raffles() -> int:
    return Raffle.objects.filter(status__iexact="finished").count()


def count_canceled_raffles() -> int:
    return Raffle.objects.filter(status__iexact="canceled").count()


def count_draft_raffles() -> int:
    return Raffle.objects.filter(status__iexact="draft").count()


def count_tickets_available() -> int:
    return RaffleTicket.objects.available().count()


def count_tickets_reserved() -> int:
    return RaffleTicket.objects.reserved().count()


def count_tickets_purchased() -> int:
    return RaffleTicket.objects.purchased().count()


def count_tickets_canceled() -> int:
    return RaffleTicket.objects.canceled().count()


def count_raffles_by_status(status: str) -> int:
    if not status:
        return 0
    return Raffle.objects.filter(status__iexact=status).count()


def count_tickets_by_status(status: str) -> int:
    if not status:
        return 0
    return RaffleTicket.objects.filter(status__iexact=status).count()


def count_raffles_with_sales() -> int:
    return Order.objects.filter(status=Order.Status.PAID).values("raffle").distinct().count()


def total_amount_paid() -> int:
    total = Order.objects.filter(status=Order.Status.PAID).aggregate(total=Coalesce(Sum("amount_paid"), 0))["total"]
    return int(total)


def count_orders_by_payment_method(method: str) -> int:
    if not method:
        return 0
    return Order.objects.filter(payment_method__iexact=method).count()


def count_orders_by_raffle(raffle_id: Optional[str]) -> int:
    if not raffle_id:
        return 0
    return Order.objects.filter(raffle_id=raffle_id).count()


def total_paid_by_raffle(raffle_id: Optional[str]) -> int:
    if not raffle_id:
        return 0
    total = Order.objects.filter(raffle_id=raffle_id, status=Order.Status.PAID).aggregate(
        total=Coalesce(Sum("amount_paid"), 0)
    )["total"]
    return int(total)


def total_gateway_fees() -> int:
    total = Order.objects.filter(status=Order.Status.PAID).aggregate(total=Coalesce(Sum("gateway_fee"), 0))["total"]
    return int(total)


def total_seller_commission() -> int:
    total = Order.objects.filter(status=Order.Status.PAID).aggregate(
        total=Coalesce(Sum("seller_commission_amount"), 0)
    )["total"]
    return int(total)


def average_ticket_sale_by_raffle(raffle_id: Optional[str]) -> int:
    if not raffle_id:
        return 0
    avg = Order.objects.filter(raffle_id=raffle_id, status=Order.Status.PAID).aggregate(avg=Avg("amount_paid"))["avg"]
    if avg is None:
        return 0
    return int(round(avg))
