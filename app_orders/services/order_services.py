from decimal import Decimal
from typing import Iterable, Optional
from datetime import datetime

from django.db import transaction
from django.contrib.auth import get_user_model

from app_core.errors import HttpError
from app_raffles.models import Raffle
from app_raffles.services.raffle_tickets_services import reserve_tickets_by_quantity
from ..models import Order

User = get_user_model()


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
    gateway_fee: int = 0,
    gateway_commission: int = 0,
    amount_paid: Optional[int] = None,
    seller_commission_percent: Optional[Decimal] = None,
    seller_commission_amount: int = 0,
) -> None:
    if total_amount <= 0:
        raise HttpError.bad_request(
            message="O valor total do pedido deve ser maior que zero",
            code="invalid_total_amount",
            details={"total_amount": total_amount},
        )

    if gateway_fee < 0:
        raise HttpError.bad_request(
            message="A taxa do gateway não pode ser negativa",
            code="invalid_gateway_fee",
            details={"gateway_fee": gateway_fee},
        )

    if gateway_commission < 0:
        raise HttpError.bad_request(
            message="A comissão do gateway não pode ser negativa",
            code="invalid_gateway_commission",
            details={"gateway_commission": gateway_commission},
        )

    if amount_paid is not None and amount_paid < 0:
        raise HttpError.bad_request(
            message="O valor pago não pode ser negativo",
            code="invalid_amount_paid",
            details={"amount_paid": amount_paid},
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
    user: Optional[User] = None,
    status: Optional[str] = None,
) -> Iterable[Order]:
    qs = Order.objects.all().prefetch_related("tickets")

    if user is not None:
        qs = qs.filter(user=user)

    if status is not None:
        _validate_order_status(status)
        qs = qs.filter(status=status)

    return qs


def get_order_by_id(order_id: str, *, user: Optional[User] = None) -> Order:
    try:
        if user is not None:
            return Order.objects.prefetch_related("tickets").get(pk=order_id, user=user)
        return Order.objects.prefetch_related("tickets").get(pk=order_id)
    except Order.DoesNotExist:
        raise HttpError.not_found(
            message="Pedido não encontrado",
            code="order_not_found",
            details={"order_id": order_id},
        )


def create_order(
    *,
    user: User,
    raffle: Raffle,
    tickets_quantity: int,
    payment_method: str,
    payment_gateway: str,
    total_amount: int,
    status: Optional[str] = None,
    gateway_fee: int = 0,
    amount_paid: Optional[int] = None,
    gateway_commission: int = 0,
    seller_commission_percent: Optional[Decimal] = None,
    seller_commission_amount: int = 0,
    gateway_transaction_id: Optional[str] = None,
    gateway_payload: Optional[dict] = None,
    card_last4: Optional[str] = None,
    card_brand: Optional[str] = None,
    card_holder_name: Optional[str] = None,
    installments: Optional[int] = None,
    pix_qr_code_payload: Optional[str] = None,
    pix_qr_code_image_url: Optional[str] = None,
    pix_expires_at: Optional[datetime] = None,
    paid_at: Optional[datetime] = None,
    expires_at: Optional[datetime] = None,
) -> Order:
    if tickets_quantity <= 0:
        raise HttpError.bad_request(
            message="Quantidade de bilhetes deve ser maior que zero",
            code="invalid_ticket_quantity",
            details={"tickets_quantity": tickets_quantity},
        )

    if not payment_method:
        raise HttpError.bad_request(
            message="Meio de pagamento é obrigatório",
            code="payment_method_required",
            details={},
        )

    if not payment_gateway:
        raise HttpError.bad_request(
            message="Gateway de pagamento é obrigatório",
            code="payment_gateway_required",
            details={},
        )

    if status is None:
        status = Order.Status.PENDING

    _validate_order_status(status)
    _validate_order_values(
        total_amount=total_amount,
        gateway_fee=gateway_fee,
        gateway_commission=gateway_commission,
        amount_paid=amount_paid,
        seller_commission_percent=seller_commission_percent,
        seller_commission_amount=seller_commission_amount,
    )

    with transaction.atomic():
        order = Order.objects.create(
            user=user,
            raffle=raffle,
            status=status,
            payment_method=payment_method,
            payment_gateway=payment_gateway,
            total_amount=total_amount,
            gateway_fee=gateway_fee,
            amount_paid=amount_paid,
            gateway_commission=gateway_commission,
            seller_commission_percent=seller_commission_percent,
            seller_commission_amount=seller_commission_amount,
            gateway_transaction_id=gateway_transaction_id,
            gateway_payload=gateway_payload,
            card_last4=card_last4,
            card_brand=card_brand,
            card_holder_name=card_holder_name,
            installments=installments,
            pix_qr_code_payload=pix_qr_code_payload,
            pix_qr_code_image_url=pix_qr_code_image_url,
            pix_expires_at=pix_expires_at,
            paid_at=paid_at,
            expires_at=expires_at,
        )

        reserve_tickets_by_quantity(
            raffle=raffle,
            user=user,
            order=order,
            quantity=tickets_quantity,
        )

    return order


def update_order(order: Order, **fields) -> Order:
    status = fields.get("status")
    if status is not None:
        _validate_order_status(status)

    total_amount = fields.get("total_amount", order.total_amount)
    gateway_fee = fields.get("gateway_fee", order.gateway_fee)
    gateway_commission = fields.get("gateway_commission", order.gateway_commission)
    amount_paid = fields.get("amount_paid", order.amount_paid)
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
        gateway_fee=gateway_fee,
        gateway_commission=gateway_commission,
        amount_paid=amount_paid,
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
