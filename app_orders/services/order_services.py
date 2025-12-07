from datetime import timedelta
from decimal import Decimal
from typing import Iterable, Optional, TYPE_CHECKING

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from app_core.errors import HttpError
from app_raffles.models import Raffle
from app_raffles.services.raffle_sellers_services import get_seller_link_by_code
from app_raffles.services.raffle_tickets_services import (
    DEFAULT_RESERVATION_MINUTES,
    reserve_tickets_by_quantity,
)
from .order_payments_services import create_payment_attempt
from ..models.order_models import Order

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractBaseUser as UserType
else:
    UserType = get_user_model()


def _get_valid_order_status() -> set[str]:
    return {choice[0] for choice in Order.Status.choices}


def _validate_order_status(status: str) -> None:
    valid_status = _get_valid_order_status()
    if status not in valid_status:
        raise HttpError.bad_request(
            message="Status de pedido inválido",
            code="invalid_order_status",
            details={
                "status": status,
                "allowed": list(valid_status),
            },
        )


def _validate_order_values(
    *,
    total_amount: int,
    seller_commission_percent: Optional[Decimal] = None,
    seller_commission_amount: int = 0,
) -> None:
    if total_amount <= 0:
        raise HttpError.bad_request(
            message="O valor total do pedido deve ser maior que zero",
            code="invalid_total_amount",
            details={"total_amount": total_amount},
        )

    if seller_commission_percent is not None:
        if seller_commission_percent <= 0 or seller_commission_percent > 100:
            raise HttpError.bad_request(
                message=(
                    "Percentual de comissão do vendedor deve ser maior que 0 "
                    "e no máximo 100"
                ),
                code="invalid_seller_commission_percent",
                details={"seller_commission_percent": str(seller_commission_percent)},
            )

    if seller_commission_amount < 0:
        raise HttpError.bad_request(
            message="O valor da comissão do vendedor não pode ser negativo",
            code="invalid_seller_commission_amount",
            details={"seller_commission_amount": seller_commission_amount},
        )


def list_orders(
    *,
    user: Optional[UserType] = None,
    status: Optional[str] = None,
) -> Iterable[Order]:
    qs = Order.objects.all().prefetch_related("tickets", "payments")

    if user is not None:
        qs = qs.filter(user=user)

    if status is not None:
        _validate_order_status(status)
        qs = qs.filter(status=status)

    return qs


def get_order_by_id(order_id: str, *, user: Optional[UserType] = None) -> Order:
    try:
        qs = Order.objects.prefetch_related("tickets", "payments")

        if user is not None:
            return qs.get(pk=order_id, user=user)
        return qs.get(pk=order_id)
    except Order.DoesNotExist:
        raise HttpError.not_found(
            message="Pedido não encontrado",
            code="order_not_found",
            details={"order_id": order_id},
        )

def create_order(
    *,
    user: UserType,
    raffle: Raffle,
    tickets_quantity: int,
    seller_code: Optional[str] = None,
) -> Order:
    if tickets_quantity <= 0:
        raise HttpError.bad_request(
            message="Quantidade de bilhetes deve ser maior que zero",
            code="invalid_ticket_quantity",
            details={"tickets_quantity": tickets_quantity},
        )

    total_amount = raffle.ticket_price * tickets_quantity

    seller_commission_percent: Optional[Decimal] = None
    seller_commission_amount = 0

    if seller_code:
        link = get_seller_link_by_code(link_code=seller_code)
        if link.raffle_id != raffle.id:
            raise HttpError.bad_request(
                message="Seller code não pertence a esta rifa",
                code="seller_code_invalid_for_raffle",
                details={"seller_code": seller_code, "raffle_id": str(raffle.id)},
            )
        seller_commission_percent = link.commission_percent
        seller_commission_amount = link.calculate_commission(
            amount_cents=total_amount
        )

    _validate_order_values(
        total_amount=total_amount,
        seller_commission_percent=seller_commission_percent,
        seller_commission_amount=seller_commission_amount,
    )

    expires_at = timezone.now() + timedelta(minutes=DEFAULT_RESERVATION_MINUTES)

    with transaction.atomic():
        order = Order.objects.create(
            user=user,
            raffle=raffle,
            status=Order.Status.PENDING,
            total_amount=total_amount,
            seller_commission_percent=seller_commission_percent,
            seller_commission_amount=seller_commission_amount,
            expires_at=expires_at,
        )

        reserve_tickets_by_quantity(
            raffle=raffle,
            user=user,
            order=order,
            quantity=tickets_quantity,
            minutes_to_expire=DEFAULT_RESERVATION_MINUTES,
        )

    return order


def update_order(order: Order, **fields) -> Order:
    status = fields.get("status")
    if status is not None:
        _validate_order_status(status)

    total_amount = fields.get("total_amount", order.total_amount)
    seller_commission_percent = fields.get(
        "seller_commission_percent",
        order.seller_commission_percent,
    )
    seller_commission_amount = fields.get(
        "seller_commission_amount",
        order.seller_commission_amount,
    )

    _validate_order_values(
        total_amount=total_amount,
        seller_commission_percent=seller_commission_percent,
        seller_commission_amount=seller_commission_amount,
    )

    for field, value in fields.items():
        if field in {"id", "user", "raffle", "order_code", "created_at"}:
            continue
        if hasattr(order, field):
            setattr(order, field, value)

    order.save()
    return order
