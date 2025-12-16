from decimal import Decimal
from typing import TYPE_CHECKING, Iterable, Optional
from datetime import datetime, timedelta

from django.db import transaction
from django.utils import timezone

from app_core.errors import HttpError
from app_raffles.models import Raffle
from app_raffles.services.raffle_tickets_services import (
    reserve_tickets_by_quantity,
    release_order_reservations,
    confirm_tickets_purchase,
)
from app_orders.models.order_models import Order, DEFAULT_ORDER_EXPIRATION_MINUTES

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractUser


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
    user: Optional["AbstractUser"] = None,
    status: Optional[str] = None,
) -> Iterable[Order]:
    """Lista pedidos, opcionalmente filtrados por usuário e/ou status."""
    qs = Order.objects.all().prefetch_related(
        "tickets",
        "payments",
        "raffle__images",
        "seller",
    ).select_related("raffle")

    if user is not None:
        qs = qs.filter(user=user)

    if status is not None:
        _validate_order_status(status)
        qs = qs.filter(status=status)

    return qs


def get_order_by_id(
    order_id: str,
    *,
    user: Optional["AbstractUser"] = None,
) -> Order:
    """Busca um pedido pelo ID."""
    try:
        qs = Order.objects.prefetch_related(
            "tickets",
            "payments",
            "raffle__images",
            "seller",
        ).select_related("raffle")
        if user is not None:
            return qs.get(pk=order_id, user=user)
        return qs.get(pk=order_id)
    except Order.DoesNotExist:
        raise HttpError.not_found(
            message="Pedido não encontrado",
            code="order_not_found",
            details={"order_id": order_id},
        )


def get_order_by_code(
    order_code: str,
    *,
    user: Optional["AbstractUser"] = None,
) -> Order:
    """Busca um pedido pelo código."""
    try:
        qs = Order.objects.prefetch_related(
            "tickets",
            "payments",
            "raffle__images",
            "seller",
        ).select_related("raffle")
        if user is not None:
            return qs.get(order_code=order_code, user=user)
        return qs.get(order_code=order_code)
    except Order.DoesNotExist:
        raise HttpError.not_found(
            message="Pedido não encontrado",
            code="order_not_found",
            details={"order_code": order_code},
        )


@transaction.atomic
def create_order(
    *,
    user: "AbstractUser",
    raffle: Raffle,
    tickets_quantity: int,
    seller_code: Optional[str] = None,
) -> Order:
    """
    Cria um novo pedido (checkout) e reserva os bilhetes.

    O pedido começa com status PENDING e expira após 15 minutos.
    Os bilhetes são reservados automaticamente.
    O valor total é calculado automaticamente (tickets_quantity * ticket_price).
    Se seller_code for informado, busca o vendedor e calcula a comissão.
    """
    from app_raffles.models import RaffleSeller

    if tickets_quantity <= 0:
        raise HttpError.bad_request(
            message="Quantidade de bilhetes deve ser maior que zero",
            code="invalid_ticket_quantity",
            details={"tickets_quantity": tickets_quantity},
        )

    # Calcula valor total automaticamente
    total_amount = raffle.ticket_price * tickets_quantity

    # Busca o vendedor pelo código, se informado
    seller = None
    seller_commission_percent = None
    seller_commission_amount = 0

    if seller_code:
        try:
            seller = RaffleSeller.objects.get(link_code=seller_code)
        except RaffleSeller.DoesNotExist:
            raise HttpError.bad_request(
                message="Código de vendedor inválido",
                code="invalid_seller_code",
                details={"seller_code": seller_code},
            )

        # Verifica se o vendedor é da mesma rifa
        if seller.raffle_id != raffle.id:
            raise HttpError.bad_request(
                message="Código de vendedor não pertence a esta rifa",
                code="seller_code_wrong_raffle",
                details={
                    "seller_code": seller_code,
                    "raffle_id": str(raffle.id),
                },
            )

        # Calcula a comissão
        seller_commission_percent = seller.commission_percent
        seller_commission_amount = seller.calculate_commission(amount_cents=total_amount)

    now = timezone.now()
    expires_at = now + timedelta(minutes=DEFAULT_ORDER_EXPIRATION_MINUTES)

    order = Order.objects.create(
        user=user,
        raffle=raffle,
        seller=seller,
        status=Order.Status.PENDING,
        total_amount=total_amount,
        tickets_quantity=tickets_quantity,
        seller_commission_percent=seller_commission_percent,
        seller_commission_amount=seller_commission_amount,
        expires_at=expires_at,
    )

    reserve_tickets_by_quantity(
        raffle=raffle,
        user=user,
        order=order,
        quantity=tickets_quantity,
        minutes_to_expire=DEFAULT_ORDER_EXPIRATION_MINUTES,
    )

    # Recarrega o order com todos os relacionamentos para serialização
    return Order.objects.prefetch_related(
        "tickets",
        "payments",
        "raffle__images",
        "seller",
    ).select_related("raffle").get(pk=order.pk)


def update_order(order: Order, **fields) -> Order:
    """Atualiza um pedido existente."""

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


@transaction.atomic
def cancel_order(order: Order) -> Order:
    """Cancela um pedido pendente e libera os bilhetes reservados."""
    if order.status != Order.Status.PENDING:
        raise HttpError.bad_request(
            message="Somente pedidos pendentes podem ser cancelados",
            code="order_cannot_be_canceled",
            details={"order_id": str(order.id), "status": order.status},
        )

    # Libera os bilhetes reservados
    release_order_reservations(order=order)

    order.status = Order.Status.CANCELED
    order.save()

    return order


@transaction.atomic
def expire_order(order: Order) -> Order:
    """Marca um pedido como expirado e libera os bilhetes reservados."""
    if order.status != Order.Status.PENDING:
        raise HttpError.bad_request(
            message="Somente pedidos pendentes podem expirar",
            code="order_cannot_expire",
            details={"order_id": str(order.id), "status": order.status},
        )

    # Libera os bilhetes reservados
    release_order_reservations(order=order)

    order.status = Order.Status.EXPIRED
    order.save()

    return order


@transaction.atomic
def confirm_order_payment(
    order: Order,
    *,
    seller_commission_percent: Optional[Decimal] = None,
    seller_commission_amount: int = 0,
) -> Order:
    """
    Confirma o pagamento do pedido.

    - Valida se o pedido está pendente e não expirou
    - Marca os bilhetes como PURCHASED
    - Atualiza o pedido para PAID
    """
    now = timezone.now()

    if order.status != Order.Status.PENDING:
        raise HttpError.bad_request(
            message="Apenas pedidos pendentes podem ser confirmados",
            code="order_not_pending",
            details={
                "order_id": str(order.pk),
                "status": order.status,
            },
        )

    if order.expires_at and order.expires_at <= now:
        # Marca como expirado e libera os tickets
        expire_order(order)
        raise HttpError.bad_request(
            message="O pedido expirou",
            code="order_expired",
            details={
                "order_id": str(order.pk),
                "expires_at": str(order.expires_at),
            },
        )

    # Confirma a compra dos bilhetes
    confirm_tickets_purchase(order=order)

    # Atualiza o pedido
    order.status = Order.Status.PAID
    order.paid_at = now
    if seller_commission_percent is not None:
        order.seller_commission_percent = seller_commission_percent
    if seller_commission_amount:
        order.seller_commission_amount = seller_commission_amount
    order.save()

    return order


@transaction.atomic
def release_expired_orders(*, raffle: Optional[Raffle] = None) -> int:
    """
    Libera todos os pedidos expirados (e seus bilhetes).

    Pode ser usado em um comando/cron para limpar reservas antigas.
    Retorna a quantidade de pedidos expirados.
    """
    now = timezone.now()

    qs = Order.objects.select_for_update().filter(
        status=Order.Status.PENDING,
        expires_at__lte=now,
    )

    if raffle is not None:
        qs = qs.filter(raffle=raffle)

    orders = list(qs)
    count = 0

    for order in orders:
        release_order_reservations(order=order)
        order.status = Order.Status.EXPIRED
        order.save()
        count += 1

    return count
