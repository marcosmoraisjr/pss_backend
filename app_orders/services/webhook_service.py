"""
Serviço para processar webhooks do Pagar.me.
"""

import logging
from typing import Optional

from django.db import transaction

from app_core.errors import HttpError
from app_orders.models.order_models import Order
from app_orders.models.order_payment_models import OrderPayment
from app_pagarme.types import (
    WebhookPayloadDict,
    WebhookOrderDataDict,
    WebhookChargeDataDict,
)

logger = logging.getLogger(__name__)


def get_payment_by_charge_id(charge_id: str) -> Optional[OrderPayment]:
    """Busca um pagamento pelo ID da charge do Pagar.me."""
    try:
        return OrderPayment.objects.select_related("order").get(
            gateway_transaction_id=charge_id
        )
    except OrderPayment.DoesNotExist:
        return None


def get_payment_by_order_code(order_code: str) -> Optional[OrderPayment]:
    """Busca o último pagamento de um pedido pelo código do pedido."""
    try:
        order = Order.objects.get(order_code=order_code)
        return order.payments.order_by("-created_at").first()
    except Order.DoesNotExist:
        return None


@transaction.atomic
def process_order_paid(data: WebhookOrderDataDict) -> Optional[OrderPayment]:
    """
    Processa evento order.paid.

    Busca o pagamento pela charge ou pelo código do pedido e marca como pago.
    """
    order_code = data.get("code")
    charges = data.get("charges", [])

    payment = None

    # Tenta encontrar o pagamento pela charge
    if charges:
        charge = charges[0]
        charge_id = charge.get("id")
        if charge_id:
            payment = get_payment_by_charge_id(charge_id)

    # Se não encontrou pela charge, tenta pelo código do pedido
    if payment is None and order_code:
        payment = get_payment_by_order_code(order_code)

    if payment is None:
        logger.warning(
            f"Pagamento não encontrado para webhook order.paid. "
            f"order_code={order_code}, charges={[c.get('id') for c in charges]}"
        )
        return None

    # Se já está pago, ignora
    if payment.status == OrderPayment.Status.PAID:
        logger.info(f"Pagamento {payment.id} já está pago. Ignorando webhook.")
        return payment

    # Extrai dados da charge
    paid_at = None
    amount_paid = None

    if charges:
        charge = charges[0]
        paid_at_str = charge.get("paid_at")
        if paid_at_str:
            from django.utils.dateparse import parse_datetime

            paid_at = parse_datetime(paid_at_str)
        amount_paid = charge.get("paid_amount") or charge.get("amount")

    # Marca como pago
    from app_orders.services.order_payment_services import mark_payment_as_paid

    payment = mark_payment_as_paid(
        payment,
        amount_paid=amount_paid,
        gateway_payload=data,
        paid_at=paid_at,
    )

    logger.info(
        f"Webhook order.paid processado: payment={payment.id}, order={payment.order.order_code}"
    )

    return payment


@transaction.atomic
def process_order_payment_failed(data: WebhookOrderDataDict) -> Optional[OrderPayment]:
    """Processa evento order.payment_failed."""
    order_code = data.get("code")
    charges = data.get("charges", [])

    payment = None

    if charges:
        charge = charges[0]
        charge_id = charge.get("id")
        if charge_id:
            payment = get_payment_by_charge_id(charge_id)

    if payment is None and order_code:
        payment = get_payment_by_order_code(order_code)

    if payment is None:
        logger.warning(
            f"Pagamento não encontrado para webhook order.payment_failed. "
            f"order_code={order_code}"
        )
        return None

    # Se já está falho, ignora
    if payment.status == OrderPayment.Status.FAILED:
        logger.info(f"Pagamento {payment.id} já está falho. Ignorando webhook.")
        return payment

    # Extrai erro da charge
    error_message = None
    if charges:
        charge = charges[0]
        last_transaction = charge.get("last_transaction", {})
        gateway_response = last_transaction.get("gateway_response", {})
        errors = gateway_response.get("errors", [])
        if errors:
            error_message = errors[0].get("message")

    from app_orders.services.order_payment_services import mark_payment_as_failed

    payment = mark_payment_as_failed(
        payment,
        error_code="payment_failed",
        error_message=error_message,
        gateway_payload=data,
    )

    logger.info(
        f"Webhook order.payment_failed processado: payment={payment.id}, order={payment.order.order_code}"
    )

    return payment


@transaction.atomic
def process_charge_paid(data: WebhookChargeDataDict) -> Optional[OrderPayment]:
    """Processa evento charge.paid."""
    charge_id = data.get("id")

    if not charge_id:
        logger.warning("Webhook charge.paid sem charge_id")
        return None

    payment = get_payment_by_charge_id(charge_id)

    if payment is None:
        logger.warning(f"Pagamento não encontrado para charge {charge_id}")
        return None

    if payment.status == OrderPayment.Status.PAID:
        logger.info(f"Pagamento {payment.id} já está pago. Ignorando webhook.")
        return payment

    paid_at_str = data.get("paid_at")
    paid_at = None
    if paid_at_str:
        from django.utils.dateparse import parse_datetime

        paid_at = parse_datetime(paid_at_str)

    amount_paid = data.get("paid_amount") or data.get("amount")

    from app_orders.services.order_payment_services import mark_payment_as_paid

    payment = mark_payment_as_paid(
        payment,
        amount_paid=amount_paid,
        gateway_payload=data,
        paid_at=paid_at,
    )

    logger.info(f"Webhook charge.paid processado: payment={payment.id}")

    return payment


@transaction.atomic
def process_charge_payment_failed(data: WebhookChargeDataDict) -> Optional[OrderPayment]:
    """Processa evento charge.payment_failed."""
    charge_id = data.get("id")

    if not charge_id:
        logger.warning("Webhook charge.payment_failed sem charge_id")
        return None

    payment = get_payment_by_charge_id(charge_id)

    if payment is None:
        logger.warning(f"Pagamento não encontrado para charge {charge_id}")
        return None

    if payment.status == OrderPayment.Status.FAILED:
        logger.info(f"Pagamento {payment.id} já está falho. Ignorando webhook.")
        return payment

    last_transaction = data.get("last_transaction", {})
    gateway_response = last_transaction.get("gateway_response", {})
    errors = gateway_response.get("errors", [])
    error_message = errors[0].get("message") if errors else None

    from app_orders.services.order_payment_services import mark_payment_as_failed

    payment = mark_payment_as_failed(
        payment,
        error_code="charge_payment_failed",
        error_message=error_message,
        gateway_payload=data,
    )

    logger.info(f"Webhook charge.payment_failed processado: payment={payment.id}")

    return payment


@transaction.atomic
def process_charge_refunded(data: WebhookChargeDataDict) -> Optional[OrderPayment]:
    """Processa evento charge.refunded."""
    charge_id = data.get("id")

    if not charge_id:
        logger.warning("Webhook charge.refunded sem charge_id")
        return None

    payment = get_payment_by_charge_id(charge_id)

    if payment is None:
        logger.warning(f"Pagamento não encontrado para charge {charge_id}")
        return None

    if payment.status == OrderPayment.Status.REFUNDED:
        logger.info(f"Pagamento {payment.id} já está reembolsado. Ignorando webhook.")
        return payment

    from app_orders.services.order_payment_services import mark_payment_as_refunded

    payment = mark_payment_as_refunded(
        payment,
        gateway_payload=data,
    )

    logger.info(f"Webhook charge.refunded processado: payment={payment.id}")

    return payment


def process_webhook(payload: WebhookPayloadDict) -> dict:
    """
    Processa um webhook do Pagar.me.

    Retorna um dicionário com o resultado do processamento.
    """
    event_type = payload.get("type")
    webhook_id = payload.get("id")
    data = payload.get("data", {})

    logger.info(f"Processando webhook {webhook_id} do tipo {event_type}")

    result = {
        "webhook_id": webhook_id,
        "event_type": event_type,
        "processed": False,
        "payment_id": None,
        "message": None,
    }

    try:
        if event_type == "order.paid":
            payment = process_order_paid(data)
            if payment:
                result["processed"] = True
                result["payment_id"] = str(payment.id)
                result["message"] = "Pagamento marcado como pago"
            else:
                result["message"] = "Pagamento não encontrado"

        elif event_type == "order.payment_failed":
            payment = process_order_payment_failed(data)
            if payment:
                result["processed"] = True
                result["payment_id"] = str(payment.id)
                result["message"] = "Pagamento marcado como falho"
            else:
                result["message"] = "Pagamento não encontrado"

        elif event_type == "charge.paid":
            payment = process_charge_paid(data)
            if payment:
                result["processed"] = True
                result["payment_id"] = str(payment.id)
                result["message"] = "Pagamento marcado como pago"
            else:
                result["message"] = "Pagamento não encontrado"

        elif event_type == "charge.payment_failed":
            payment = process_charge_payment_failed(data)
            if payment:
                result["processed"] = True
                result["payment_id"] = str(payment.id)
                result["message"] = "Pagamento marcado como falho"
            else:
                result["message"] = "Pagamento não encontrado"

        elif event_type == "charge.refunded":
            payment = process_charge_refunded(data)
            if payment:
                result["processed"] = True
                result["payment_id"] = str(payment.id)
                result["message"] = "Pagamento marcado como reembolsado"
            else:
                result["message"] = "Pagamento não encontrado"

        else:
            result["message"] = f"Evento {event_type} não processado (ignorado)"
            logger.debug(f"Evento de webhook ignorado: {event_type}")

    except Exception as e:
        logger.exception(f"Erro ao processar webhook {webhook_id}: {e}")
        result["message"] = f"Erro ao processar: {str(e)}"
        raise

    return result
