# app_orders/services/order_payments_services.py
from decimal import Decimal
from typing import Optional
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from app_core.errors import HttpError
from app_core.integrations.pagarme.pagarme_order_service import PagarmeOrderService
from ..models.order_models import Order
from ..models.order_payments_models import Payment



def _get_valid_payment_status() -> set[str]:
    return {choice[0] for choice in Payment.Status.choices}


def _get_valid_payment_methods() -> set[str]:
    return {choice[0] for choice in Payment.PaymentMethod.choices}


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


def _validate_payment_method(payment_method: str) -> None:
    valid_methods = _get_valid_payment_methods()
    if payment_method not in valid_methods:
        raise HttpError.bad_request(
            message="Meio de pagamento inválido",
            code="invalid_payment_method",
            details={"payment_method": payment_method, "allowed": list(valid_methods)},
        )


def _validate_payment_values(
    *,
    amount: int,
    gateway_fee: int = 0,
    gateway_commission: int = 0,
) -> None:
    if amount <= 0:
        raise HttpError.bad_request(
            message="O valor da tentativa de pagamento deve ser maior que zero",
            code="invalid_payment_amount",
            details={"amount": amount},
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


def create_payment_attempt(
    *,
    order: Order,
    payment_method: str,
    payment_gateway: str,
    amount: int,
    seller_commission_percent: Optional[Decimal] = None,
    seller_commission_amount: int = 0,
    installments: Optional[int] = None,
    card_token: Optional[str] = None,
) -> Payment:
    pagarmeService = PagarmeOrderService()

    if payment_method != Payment.Method.PIX:
        raise HttpError.bad_request(
            message="Apenas PIX implementado neste fluxo",
            code="payment_method_not_supported",
        )

    pagarme_order = pagarmeService.create_pix_payment(
        order_code=str(order.id),
        amount=amount,
        raffle_id=str(order.raffle_id),
        expires_at=order.expires_at,
        customer_id=str(order.user.id),
    )

    # --------------------------------------------------
    # 2. Extrair dados necessários da resposta da Pagar.me
    # --------------------------------------------------

    # Sempre vem pelo menos 1 charge
    charge = pagarme_order.charges[0]

    gateway_transaction_id = charge.id

    transaction = charge.last_transaction
    pix_data = getattr(transaction, "pix", None)

    pix_qr_code_payload = getattr(pix_data, "qr_code", None)
    pix_qr_code_image_url = getattr(pix_data, "qr_code_base64", None)
    pix_expires_at = getattr(pix_data, "expires_at", None)

    # payload completo para debug / auditoria
    gateway_payload = pagarme_order.to_dict()

    # Status inicial do pagamento
    status = Payment.Status.PENDING

    # ----------------------------
    # 3. Validar valores internos
    # ----------------------------
    _validate_payment_method(payment_method)
    _validate_payment_values(
        amount=amount,
        gateway_fee=0,
        gateway_commission=0,
    )

    # ----------------------------
    # 4. Criar registro interno
    # ----------------------------
    with transaction.atomic():
        attempt_number = (order.payments.count() or 0) + 1

        payment = Payment.objects.create(
            order=order,
            attempt_number=attempt_number,
            status=status,
            payment_method=payment_method,
            amount=amount,
            seller_commission_percent=seller_commission_percent,
            seller_commission_amount=seller_commission_amount,
            payment_gateway=payment_gateway,

            # Dados vindos da Pagar.me
            gateway_transaction_id=gateway_transaction_id,
            gateway_payload=gateway_payload,

            pix_qr_code_payload=pix_qr_code_payload,
            pix_qr_code_image_url=pix_qr_code_image_url,
            pix_expires_at=pix_expires_at,
        )

    return payment
