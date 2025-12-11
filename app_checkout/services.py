import logging
from datetime import timedelta
from typing import Literal, Optional, TypedDict

from django.db import transaction
from django.utils import timezone

from app_orders.models import Order, OrderPayment
from app_pagarme.client import PagarmeClient
from app_pagarme.types import OrderRequestDict
from app_raffles.models import Raffle, RaffleTicket

logger = logging.getLogger(__name__)

PIX_EXPIRES_IN_SECONDS = 900  # 15 minutos


class CardData(TypedDict):
    number: str
    holder_name: str
    exp_month: int
    exp_year: int
    cvv: str
    installments: int


class CheckoutResult(TypedDict):
    order: Order
    payment: OrderPayment


class CheckoutService:
    """Serviço para processar checkout de rifas."""

    def __init__(self):
        self.pagarme_client = PagarmeClient()

    def _get_user_name(self, user) -> str:
        """Retorna o nome completo do usuário ou username como fallback."""
        full_name = f"{user.first_name} {user.last_name}".strip()
        return full_name if full_name else user.username

    def _get_user_cpf(self, user) -> str:
        """Retorna o CPF do usuário via Avatar."""
        if hasattr(user, "avatar") and user.avatar and user.avatar.cpf:
            return user.avatar.cpf
        raise ValueError("Usuário não possui CPF cadastrado.")

    def _get_user_billing_address(self, user) -> dict:
        """Retorna o endereço de cobrança do usuário."""
        if not hasattr(user, "address") or not user.address:
            raise ValueError("Usuário não possui endereço cadastrado.")

        address = user.address
        # Formato Pagarme: line_1 = "número, rua, bairro"
        line_1 = f"{address.number}, {address.street}, {address.neighborhood}"

        return {
            "line_1": line_1[:256],  # Max 256 chars
            "line_2": address.complement[:128] if address.complement else "",
            "zip_code": address.zip_code,
            "city": address.city,
            "state": address.state,
            "country": "BR",
        }

    def _build_pix_payment(self) -> dict:
        """Constrói o payload de pagamento PIX."""
        return {
            "payment_method": "pix",
            "pix": {
                "expires_in": PIX_EXPIRES_IN_SECONDS,
            },
        }

    def _build_credit_card_payment(
        self, card_data: CardData, user_cpf: str, billing_address: dict
    ) -> dict:
        """Constrói o payload de pagamento com cartão de crédito."""
        return {
            "payment_method": "credit_card",
            "credit_card": {
                "operation_type": "auth_and_capture",
                "installments": card_data["installments"],
                "card": {
                    "number": card_data["number"],
                    "holder_name": card_data["holder_name"],
                    "holder_document": user_cpf,
                    "exp_month": card_data["exp_month"],
                    "exp_year": card_data["exp_year"],
                    "cvv": card_data["cvv"],
                    "billing_address": billing_address,
                },
            },
        }

    def _extract_card_info(self, pagarme_response: dict) -> dict:
        """Extrai informações do cartão da resposta do Pagarme."""
        charge = pagarme_response.get("charges", [{}])[0]
        last_transaction = charge.get("last_transaction", {})
        card = last_transaction.get("card", {})

        return {
            "card_last4": card.get("last_four_digits"),
            "card_brand": card.get("brand"),
            "card_holder_name": card.get("holder_name"),
        }

    def _extract_pix_info(self, pagarme_response: dict) -> dict:
        """Extrai informações do PIX da resposta do Pagarme."""
        charge = pagarme_response.get("charges", [{}])[0]
        last_transaction = charge.get("last_transaction", {})

        return {
            "pix_qr_code_payload": last_transaction.get("qr_code"),
            "pix_qr_code_image_url": last_transaction.get("qr_code_url"),
        }

    @transaction.atomic
    def create_checkout(
        self,
        user,
        raffle: Raffle,
        tickets_quantity: int,
        payment_method: Literal["pix", "credit_card"],
        card_data: Optional[CardData] = None,
    ) -> CheckoutResult:
        
        # Validar dados do usuário
        user_name = self._get_user_name(user)
        user_cpf = self._get_user_cpf(user)

        # Para cartão, validar endereço
        billing_address = None
        if payment_method == "credit_card":
            billing_address = self._get_user_billing_address(user)

        # Buscar bilhetes disponíveis
        available_tickets = (
            RaffleTicket.objects.select_for_update()
            .filter(raffle=raffle, status=RaffleTicket.Status.AVAILABLE)
            .order_by("number")[:tickets_quantity]
        )

        if len(available_tickets) < tickets_quantity:
            raise ValueError(
                f"Não há bilhetes suficientes disponíveis. "
                f"Disponíveis: {len(available_tickets)}, Solicitados: {tickets_quantity}"
            )

        # Calcular valor total
        total_amount = raffle.ticket_price * tickets_quantity
        expires_at = timezone.now() + timedelta(seconds=PIX_EXPIRES_IN_SECONDS)

        # Criar Order
        order = Order.objects.create(
            user=user,
            raffle=raffle,
            status=Order.Status.PENDING,
            total_amount=total_amount,
            expires_at=expires_at if payment_method == "pix" else None,
        )

        # Reservar bilhetes
        ticket_ids = [ticket.id for ticket in available_tickets]
        RaffleTicket.objects.filter(id__in=ticket_ids).update(
            status=RaffleTicket.Status.RESERVED,
            user=user,
            order=order,
            reserved_until=expires_at if payment_method == "pix" else None,
        )

        if payment_method == "pix":
            payment_payload = self._build_pix_payment()
        else:
            payment_payload = self._build_credit_card_payment(
                card_data, user_cpf, billing_address
            )

        pagarme_order_data: OrderRequestDict = {
            "customer": {
                "name": user_name,
                "email": user.email,
                "document": user_cpf,
                "document_type": "CPF",
                "type": "individual",
            },
            "items": [
                {
                    "amount": total_amount,
                    "description": f"Bilhetes Rifa: {raffle.title}",
                    "quantity": 1,
                    "code": str(order.id),
                }
            ],
            "payments": [payment_payload],
            "code": str(order.id),
        }

        pagarme_response = self.pagarme_client.create_order(pagarme_order_data)

        charge = pagarme_response.get("charges", [{}])[0]
        charge_status = charge.get("status", "pending")

        status_map = {
            "pending": OrderPayment.Status.PENDING,
            "processing": OrderPayment.Status.PROCESSING,
            "paid": OrderPayment.Status.PAID,
            "failed": OrderPayment.Status.FAILED,
            "canceled": OrderPayment.Status.CANCELED,
        }
        payment_status = status_map.get(charge_status, OrderPayment.Status.PENDING)

        payment_extra_data = {}
        installments = 1

        if payment_method == "pix":
            pix_info = self._extract_pix_info(pagarme_response)
            payment_extra_data.update(pix_info)
            payment_extra_data["pix_expires_at"] = expires_at
            payment_extra_data["expires_at"] = expires_at
        else:
            card_info = self._extract_card_info(pagarme_response)
            payment_extra_data.update(card_info)
            installments = card_data.get("installments", 1)

        payment = OrderPayment.objects.create(
            order=order,
            status=payment_status,
            payment_method=(
                OrderPayment.PaymentMethod.PIX
                if payment_method == "pix"
                else OrderPayment.PaymentMethod.CREDIT_CARD
            ),
            payment_gateway="pagarme",
            amount=total_amount,
            installments=installments,
            gateway_transaction_id=pagarme_response.get("id"),
            gateway_payload=pagarme_response,
            **payment_extra_data,
        )

        if payment_status == OrderPayment.Status.PAID:
            order.status = Order.Status.PAID
            order.paid_at = timezone.now()
            order.save()

            RaffleTicket.objects.filter(id__in=ticket_ids).update(
                status=RaffleTicket.Status.PURCHASED,
                purchased_at=timezone.now(),
                reserved_until=None,
            )

        logger.info(
            f"Checkout criado com sucesso. Order: {order.id}, Payment: {payment.id}, "
            f"Method: {payment_method}, Status: {payment_status}"
        )

        return {"order": order, "payment": payment}
