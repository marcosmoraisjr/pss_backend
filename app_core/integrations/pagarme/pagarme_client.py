from __future__ import annotations
import httpx
from functools import lru_cache
from typing import Any, Dict, Optional
from django.conf import settings


class PagarmeClient:
    BASE_URL = "https://api.pagar.me/core/v5"

    def __init__(
        self,
        api_key: str,
        timeout: float = 15.0,
        referer: str = "portosegurodasorte",
    ):
        self.api_key = api_key
        self.timeout = timeout
        self.referer = referer

        self.client = httpx.Client(
            base_url=self.BASE_URL,
            timeout=self.timeout,
            headers={
                "Authorization": f"Basic {self.api_key}:",
                "Content-Type": "application/json",
                "X-PagarMe-User-Agent": self.referer,
            },
        )

    def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        response = self.client.request(
            method=method,
            url=path,
            json=data,
            params=params,
        )

        if response.status_code >= 400:
            raise Exception(
                f"Pagar.me Error {response.status_code}: {response.text}"
            )

        return response.json()

    def get(self, path: str, params: Optional[Dict] = None):
        return self._request("GET", path, params=params)

    def post(self, path: str, data: Optional[Dict] = None):
        return self._request("POST", path, data=data)

    def create_order(self, payload: Dict) -> Dict:
        return self.post("/orders", payload)

    def get_order(self, order_id: str) -> Dict:
        return self.get(f"/orders/{order_id}")

    def capture_transaction(self, transaction_id: str, payload: Dict) -> Dict:
        return self.post(f"/transactions/{transaction_id}/capture", payload)



@lru_cache
def get_pagarme_client() -> PagarmeClient:
    return PagarmeClient(
        api_key=settings.PAGARME_SECRET_KEY,
        referer="portosegurodasorte",
    )
