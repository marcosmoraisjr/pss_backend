import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Iterable, Optional

from django.db import transaction
from django.utils import timezone

from app_core.errors import HttpError
from app_orders.models.order_models import Order
from app_orders.models.order_payment_models import OrderPayment

if TYPE_CHECKING:
    from django.contrib.auth.models import AbstractUser

logger = logging.getLogger(__name__)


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
    from app_orders.services.websocket_service import (
        notify_order_status_change,
        notify_payment_update,
    )

    if payment.status == OrderPayment.Status.PAID:
        raise HttpError.bad_request(
            message="Este pagamento já está marcado como pago",
            code="payment_already_paid",
            details={"payment_id": str(payment.id)},
        )

    previous_status = payment.status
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
    previous_order_status = order.status
    order.status = Order.Status.PAID
    order.paid_at = payment.paid_at
    order.save()

    # Notifica via WebSocket
    notify_payment_update(payment, message="Pagamento confirmado!")
    notify_order_status_change(
        order,
        previous_status=previous_order_status,
        message="Pagamento confirmado! Seu pedido foi pago.",
    )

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
    from app_orders.services.websocket_service import (
        notify_order_status_change,
        notify_payment_update,
    )

    payment.status = OrderPayment.Status.FAILED
    payment.error_code = error_code
    payment.error_message = error_message

    if gateway_payload:
        payment.gateway_payload = gateway_payload

    payment.save()

    # Notifica falha do pagamento
    notify_payment_update(payment, message=error_message or "Pagamento falhou.")

    # Se não há mais pagamentos pendentes ou em processamento, marca o pedido como falho
    order = payment.order
    has_pending = order.payments.filter(
        status__in=[OrderPayment.Status.PENDING, OrderPayment.Status.PROCESSING]
    ).exists()

    if not has_pending and order.status == Order.Status.PENDING:
        previous_status = order.status
        order.status = Order.Status.FAILED
        order.save()

        notify_order_status_change(
            order,
            previous_status=previous_status,
            message="Todas as tentativas de pagamento falharam.",
        )

    return payment


@transaction.atomic
def mark_payment_as_refunded(
    payment: OrderPayment,
    *,
    gateway_payload: Optional[dict] = None,
) -> OrderPayment:
    """Marca um pagamento como reembolsado."""
    from app_orders.services.websocket_service import notify_payment_update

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

    # Notifica reembolso
    notify_payment_update(payment, message="Pagamento reembolsado.")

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


# =============================================================================
# INTEGRAÇÃO COM PAGAR.ME
# =============================================================================

PIX_EXPIRATION_SECONDS = 900  # 15 minutos


@transaction.atomic
def create_pix_payment(*, order: Order) -> OrderPayment:
    """
    Cria um pagamento PIX integrando com o Pagar.me.

    - Valida se o pedido está ativo (pendente e não expirado)
    - Cria o pedido no Pagar.me com pagamento PIX
    - Salva o OrderPayment com os dados do QR Code
    """
    from app_pagarme.client import PagarmeClient
    from app_pagarme.exceptions import PagarmeError

    # Valida se o pedido está ativo
    if not order.is_active:
        raise HttpError.bad_request(
            message="Pedido não está mais ativo para pagamento",
            code="order_not_active",
            details={
                "order_id": str(order.id),
                "status": order.status,
                "is_active": order.is_active,
            },
        )

    # Busca dados do usuário
    user = order.user
    avatar = getattr(user, "avatar", None)
    cpf_value = avatar.cpf if avatar and avatar.cpf else None

    if not cpf_value:
        raise HttpError.bad_request(
            message="CPF do usuário é obrigatório para pagamento PIX",
            code="user_cpf_required",
            details={"user_id": str(user.id)},
        )

    # Valida telefone
    if not avatar or not avatar.phone_area_code or not avatar.phone_number:
        raise HttpError.bad_request(
            message="Telefone do usuário é obrigatório para pagamento PIX",
            code="user_phone_required",
            details={"user_id": str(user.id)},
        )

    # Monta o payload para o Pagar.me
    pagarme_order_data = {
        "customer": {
            "name": user.get_full_name() or user.username,
            "email": user.email,
            "document": cpf_value,
            "document_type": "CPF",
            "type": "individual",
            "phones": {
                "home_phone": avatar.home_phone,
            },
        },
        "items": [
            {
                "amount": order.total_amount,
                "description": f"Bilhetes - {order.raffle.title}",
                "quantity": order.tickets_quantity,
                "code": str(order.id),
            }
        ],
        "payments": [
            {
                "payment_method": "pix",
                "pix": {
                    "expires_in": PIX_EXPIRATION_SECONDS,
                },
            }
        ],
        "code": order.order_code,
    }

    try:
        client = PagarmeClient()
        pagarme_response = client.create_order(pagarme_order_data)
    except PagarmeError as e:
        logger.error(f"Erro ao criar pedido no Pagar.me: {e}")
        raise HttpError.internal(
            message="Erro ao processar pagamento",
            code="pagarme_error",
            details={"error": str(e)},
        )

    # Extrai dados do PIX da resposta
    charges = pagarme_response.get("charges", [])
    if not charges:
        raise HttpError.internal(
            message="Resposta inválida do gateway de pagamento",
            code="pagarme_invalid_response",
            details={"response": pagarme_response},
        )

    charge = charges[0]
    last_transaction = charge.get("last_transaction", {})

    pix_qr_code = last_transaction.get("qr_code")
    pix_qr_code_url = last_transaction.get("qr_code_url")
    gateway_transaction_id = charge.get("id")

    # Calcula expiração do PIX
    pix_expires_at = timezone.now() + timedelta(seconds=PIX_EXPIRATION_SECONDS)

    # Cria o OrderPayment
    payment = OrderPayment.objects.create(
        order=order,
        status=OrderPayment.Status.PENDING,
        payment_method=OrderPayment.PaymentMethod.PIX,
        payment_gateway="pagarme",
        amount=order.total_amount,
        gateway_transaction_id=gateway_transaction_id,
        gateway_payload=pagarme_response,
        pix_qr_code_payload=pix_qr_code,
        pix_qr_code_image_url=pix_qr_code_url,
        pix_expires_at=pix_expires_at,
        expires_at=pix_expires_at,
    )

    logger.info(f"Pagamento PIX criado: {payment.id} para pedido {order.order_code}")

    return payment
