from __future__ import annotations
from typing import Optional
from datetime import datetime

from pagarmeapisdk.pagarmeapisdk_client import PagarmeapisdkClient
from pagarmeapisdk.models.create_order_request import CreateOrderRequest
from pagarmeapisdk.models.get_order_response import GetOrderResponse

from app_core.integrations.pagarme.pagarme_client import get_pagarme_client


class PagarmeOrderService:
    def __init__(self, client: Optional[PagarmeapisdkClient] = None) -> None:
        self.client: PagarmeapisdkClient = client or get_pagarme_client()


    def create_pix_payment(
        self,
        *,
        amount: int,
        order_id: str,
        raffle_id: str,
        customer: str,
        expires_at: datetime,
        idempotency_key: Optional[str] = None,
    ) -> GetOrderResponse:
        """
        Documentação:
        https://docs.pagar.me/reference/criar-pedido-2
        """
        expires_at_iso = expires_at.astimezone().isoformat()

        body = CreateOrderRequest(
            code=order_id,
            customer={
                "name": customer
            },
            items=[
                {
                    "amount": amount,
                    "code": raffle_id,
                    "quantity": 1,
                }
            ],
            payments=[
                {
                    "payment_method": "pix",
                    "amount": amount,
                    "pix": {
                        "expires_at": expires_at_iso,
                    },
                }
            ],
        )

        return self.client.orders.create_order(body, idempotency_key)

    # ---------------------------------------------------------
    # Obter pagamento PIX (consulta pedido)
    # ---------------------------------------------------------
    def get_payment(self, order_id: str) -> GetOrderResponse:
        return self.client.orders.get_order(order_id)
