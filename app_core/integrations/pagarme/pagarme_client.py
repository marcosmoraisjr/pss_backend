from __future__ import annotations
from functools import lru_cache
from django.conf import settings
from pagarmeapisdk.pagarmeapisdk_client import PagarmeapisdkClient


@lru_cache
def get_pagarme_client() -> PagarmeapisdkClient:
    return PagarmeapisdkClient(
        service_referer_name="portosegurodasorte",
        basic_auth_user_name=settings.PAGARME_SECRET_KEY,
        basic_auth_password="",
    )