from datetime import datetime
from typing import TYPE_CHECKING, Iterable, Optional

from django.db import transaction
from django.utils import timezone

from app_core.errors import HttpError
from app_orders.models.order_models import Order
from app_orders.models.order_payment_models import OrderPayment

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractUser


def _get_valid_payment_status() -> set[str]:
    return {choice[0] for choice in OrderPayment.Status.choices}


def _validate_payment_status(status: str) -> None:
    valid_status = _get_valid_payment_status()
    if status not in valid_status:
        raise HttpError.bad_request(
            message="Status de pagamento inválido",
            code="invalid_payment_status",
            details={
                "status": status,
                "allowed": list(valid_status),
            },
        )


def _get_valid_payment_method() -> set[str]:
    return {choice[0] for choice in OrderPayment.PaymentMethod.choices}


def _validate_payment_method(payment_method: str) -> None:
    valid_methods = _get_valid_payment_method()
    if payment_method not in valid_methods:
        raise HttpError.bad_request(
            message="Meio de pagamento inválido",
            code="invalid_payment_method",
            details={
                "payment_method": payment_method,
                "allowed": list(valid_methods),
            },
        )


def list_order_payments(
    *,
    order: Optional[Order] = None,
    status: Optional[str] = None,
) -> Iterable[OrderPayment]:
    """Lista pagamentos, opcionalmente filtrados por pedido e/ou status."""
    qs = OrderPayment.objects.all()

    if order is not None:
        qs = qs.filter(order=order)

    if status is not None:
        _validate_payment_status(status)
        qs = qs.filter(status=status)

    return qs


def get_payment_by_id(
    payment_id: str,
    *,
    user: Optional["AbstractUser"] = None,
) -> OrderPayment:
    """Busca um pagamento pelo ID."""
    try:
        qs = OrderPayment.objects.select_related("order")
        if user is not None:
            return qs.get(pk=payment_id, order__user=user)
        return qs.get(pk=payment_id)
    except OrderPayment.DoesNotExist:
        raise HttpError.not_found(
            message="Pagamento não encontrado",
            code="payment_not_found",
            details={"payment_id": payment_id},
        )


def get_payment_by_gateway_transaction_id(
    gateway_transaction_id: str,
) -> OrderPayment:
    """Busca um pagamento pelo ID da transação no gateway."""
    try:
        return OrderPayment.objects.select_related("order").get(
            gateway_transaction_id=gateway_transaction_id
        )
    except OrderPayment.DoesNotExist:
        raise HttpError.not_found(
            message="Pagamento não encontrado",
            code="payment_not_found",
            details={"gateway_transaction_id": gateway_transaction_id},
        )


def create_payment(
    *,
    order: Order,
    payment_method: str,
    payment_gateway: str,
    amount: int,
    gateway_transaction_id: Optional[str] = None,
    gateway_payload: Optional[dict] = None,
    card_last4: Optional[str] = None,
    card_brand: Optional[str] = None,
    card_holder_name: Optional[str] = None,
    installments: int = 1,
    pix_qr_code_payload: Optional[str] = None,
    pix_qr_code_image_url: Optional[str] = None,
    pix_expires_at: Optional[datetime] = None,
    expires_at: Optional[datetime] = None,
) -> OrderPayment:
    """Cria uma nova tentativa de pagamento para um pedido."""

    _validate_payment_method(payment_method)

    if amount <= 0:
        raise HttpError.bad_request(
            message="O valor do pagamento deve ser maior que zero",
            code="invalid_payment_amount",
            details={"amount": amount},
        )

    if not payment_gateway:
        raise HttpError.bad_request(
            message="Gateway de pagamento é obrigatório",
            code="payment_gateway_required",
            details={},
        )

    payment = OrderPayment.objects.create(
        order=order,
        status=OrderPayment.Status.PENDING,
        payment_method=payment_method,
        payment_gateway=payment_gateway,
        amount=amount,
        gateway_transaction_id=gateway_transaction_id,
        gateway_payload=gateway_payload,
        card_last4=card_last4,
        card_brand=card_brand,
        card_holder_name=card_holder_name,
        installments=installments,
        pix_qr_code_payload=pix_qr_code_payload,
        pix_qr_code_image_url=pix_qr_code_image_url,
        pix_expires_at=pix_expires_at,
        expires_at=expires_at,
    )

    return payment


def update_payment(payment: OrderPayment, **fields) -> OrderPayment:
    """Atualiza um pagamento existente."""

    status = fields.get("status")
    if status is not None:
        _validate_payment_status(status)

    for field, value in fields.items():
        if field in {"id", "order", "created_at"}:
            continue
        if hasattr(payment, field):
            setattr(payment, field, value)

    payment.save()
    return payment


@transaction.atomic
def mark_payment_as_paid(
    payment: OrderPayment,
    *,
    amount_paid: Optional[int] = None,
    gateway_transaction_id: Optional[str] = None,
    gateway_payload: Optional[dict] = None,
    paid_at: Optional[datetime] = None,
) -> OrderPayment:
    """
    Marca um pagamento como pago e atualiza o status do pedido.
    """
    if payment.status == OrderPayment.Status.PAID:
        raise HttpError.bad_request(
            message="Este pagamento já está marcado como pago",
            code="payment_already_paid",
            details={"payment_id": str(payment.id)},
        )

    payment.status = OrderPayment.Status.PAID
    payment.amount_paid = amount_paid or payment.amount
    payment.paid_at = paid_at or timezone.now()

    if gateway_transaction_id:
        payment.gateway_transaction_id = gateway_transaction_id
    if gateway_payload:
        payment.gateway_payload = gateway_payload

    payment.save()

    # Atualiza o pedido
    order = payment.order
    order.status = Order.Status.PAID
    order.paid_at = payment.paid_at
    order.save()

    return payment


@transaction.atomic
def mark_payment_as_failed(
    payment: OrderPayment,
    *,
    error_code: Optional[str] = None,
    error_message: Optional[str] = None,
    gateway_payload: Optional[dict] = None,
) -> OrderPayment:
    """
    Marca um pagamento como falho.
    O status do pedido só muda se não houver outras tentativas pendentes.
    """
    payment.status = OrderPayment.Status.FAILED
    payment.error_code = error_code
    payment.error_message = error_message

    if gateway_payload:
        payment.gateway_payload = gateway_payload

    payment.save()

    # Se não há mais pagamentos pendentes ou em processamento, marca o pedido como falho
    order = payment.order
    has_pending = order.payments.filter(
        status__in=[OrderPayment.Status.PENDING, OrderPayment.Status.PROCESSING]
    ).exists()

    if not has_pending and order.status == Order.Status.PENDING:
        order.status = Order.Status.FAILED
        order.save()

    return payment


@transaction.atomic
def mark_payment_as_refunded(
    payment: OrderPayment,
    *,
    gateway_payload: Optional[dict] = None,
) -> OrderPayment:
    """Marca um pagamento como reembolsado."""
    if payment.status != OrderPayment.Status.PAID:
        raise HttpError.bad_request(
            message="Somente pagamentos pagos podem ser reembolsados",
            code="payment_not_paid",
            details={"payment_id": str(payment.id), "status": payment.status},
        )

    payment.status = OrderPayment.Status.REFUNDED

    if gateway_payload:
        payment.gateway_payload = gateway_payload

    payment.save()

    return payment


def cancel_payment(payment: OrderPayment) -> OrderPayment:
    """Cancela um pagamento pendente."""
    if payment.status not in [OrderPayment.Status.PENDING, OrderPayment.Status.PROCESSING]:
        raise HttpError.bad_request(
            message="Somente pagamentos pendentes ou em processamento podem ser cancelados",
            code="payment_cannot_be_canceled",
            details={"payment_id": str(payment.id), "status": payment.status},
        )

    payment.status = OrderPayment.Status.CANCELED
    payment.save()

    return payment
