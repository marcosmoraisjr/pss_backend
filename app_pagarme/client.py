"""
Cliente de integração com a API Pagar.me v5.

Este módulo fornece uma classe cliente para interagir com a API do Pagar.me,
implementando autenticação Basic Auth e métodos para criação e consulta de pedidos.
"""

import base64
import logging
from typing import Optional

import requests
from django.conf import settings

from .exceptions import (
    PagarmeAuthenticationError,
    PagarmeBadRequestError,
    PagarmeError,
    PagarmeNotFoundError,
    PagarmeRateLimitError,
    PagarmeServerError,
    PagarmeValidationError,
)
from .types import OrderRequestDict, OrderResponseDict

logger = logging.getLogger(__name__)


class PagarmeClient:
    """
    Cliente para integração com a API Pagar.me v5.

    Exemplo de uso:
        client = PagarmeClient()

        # Criar um pedido
        order = client.create_order({
            "customer": {
                "name": "João Silva",
                "email": "joao@email.com",
                "document": "12345678909",
                "document_type": "CPF",
                "type": "individual",
                "phones": {
                    "mobile_phone": {
                        "country_code": "55",
                        "area_code": "11",
                        "number": "999999999"
                    }
                }
            },
            "items": [{
                "amount": 10000,  # R$ 100,00 em centavos
                "description": "Produto Teste",
                "quantity": 1,
                "code": "PROD-001"
            }],
            "payments": [{
                "payment_method": "pix",
                "pix": {
                    "expires_in": 3600  # 1 hora
                }
            }]
        })

        # Buscar um pedido
        order = client.get_order("or_xxxxxxxxxxxxxxxx")
    """

    BASE_URL = "https://api.pagar.me/core/v5"
    TIMEOUT = 30  # segundos

    def __init__(self, secret_key: Optional[str] = None):
        """
        Inicializa o cliente Pagar.me.

        Args:
            secret_key: Chave secreta da API. Se não fornecida, usa PAGARME_SECRET_KEY
                       das settings do Django.
        """
        self._secret_key = secret_key or getattr(settings, "PAGARME_SECRET_KEY", None)

        if not self._secret_key:
            raise PagarmeError(
                "Chave secreta do Pagar.me não configurada. "
                "Defina PAGARME_SECRET_KEY nas settings."
            )

        self._session = requests.Session()
        self._session.headers.update(self._get_headers())

    def _get_headers(self) -> dict[str, str]:
        """Retorna os headers padrão para as requisições."""
        # Basic Auth: secret_key:  (password vazio)
        auth_string = f"{self._secret_key}:"
        auth_bytes = auth_string.encode("utf-8")
        auth_base64 = base64.b64encode(auth_bytes).decode("utf-8")

        return {
            "Authorization": f"Basic {auth_base64}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _handle_response(self, response: requests.Response) -> dict:
        """
        Processa a resposta da API e trata erros.

        Args:
            response: Objeto Response do requests.

        Returns:
            Dados JSON da resposta.

        Raises:
            PagarmeAuthenticationError: Erro de autenticação (401).
            PagarmeBadRequestError: Requisição inválida (400).
            PagarmeNotFoundError: Recurso não encontrado (404).
            PagarmeValidationError: Erro de validação (422).
            PagarmeRateLimitError: Limite de requisições (429).
            PagarmeServerError: Erro interno do servidor (5xx).
            PagarmeError: Outros erros.
        """
        try:
            data = response.json() if response.content else {}
        except ValueError:
            data = {"raw_response": response.text}

        status_code = response.status_code

        if 200 <= status_code < 300:
            return data

        message = data.get("message", "Erro desconhecido na API Pagar.me")

        if status_code == 400:
            logger.warning(f"Pagar.me Bad Request: {message}", extra={"data": data})
            raise PagarmeBadRequestError(message, status_code, data)

        if status_code == 401:
            logger.error("Pagar.me Authentication Error: Chave de API inválida")
            raise PagarmeAuthenticationError(
                "Chave de API inválida", status_code, data
            )

        if status_code == 404:
            logger.warning(f"Pagar.me Not Found: {message}")
            raise PagarmeNotFoundError(message, status_code, data)

        if status_code == 422:
            errors = data.get("errors", {})
            logger.warning(
                f"Pagar.me Validation Error: {message}", extra={"errors": errors}
            )
            raise PagarmeValidationError(message, errors, status_code, data)

        if status_code == 429:
            logger.warning("Pagar.me Rate Limit: Muitas requisições")
            raise PagarmeRateLimitError(
                "Limite de requisições excedido", status_code, data
            )

        if status_code >= 500:
            logger.error(f"Pagar.me Server Error: {message}")
            raise PagarmeServerError(
                "Erro interno no servidor Pagar.me", status_code, data
            )

        logger.error(f"Pagar.me Unknown Error: {status_code} - {message}")
        raise PagarmeError(message, status_code, data)

    def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> dict:
        """
        Executa uma requisição HTTP para a API Pagar.me.

        Args:
            method: Método HTTP (GET, POST, PUT, DELETE, etc).
            endpoint: Endpoint da API (sem a base URL).
            data: Dados para enviar no body (JSON).
            params: Query parameters.

        Returns:
            Dados JSON da resposta.
        """
        url = f"{self.BASE_URL}/{endpoint.lstrip('/')}"

        logger.debug(f"Pagar.me Request: {method} {url}")

        try:
            response = self._session.request(
                method=method,
                url=url,
                json=data,
                params=params,
                timeout=self.TIMEOUT,
            )
        except requests.exceptions.Timeout:
            logger.error(f"Pagar.me Timeout: {method} {url}")
            raise PagarmeError("Timeout na requisição para Pagar.me")
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Pagar.me Connection Error: {e}")
            raise PagarmeError("Erro de conexão com Pagar.me")
        except requests.exceptions.RequestException as e:
            logger.error(f"Pagar.me Request Error: {e}")
            raise PagarmeError(f"Erro na requisição para Pagar.me: {e}")

        return self._handle_response(response)

    # =========================================================================
    # MÉTODOS DE PEDIDOS (ORDERS)
    # =========================================================================

    def create_order(self, order_data: OrderRequestDict) -> OrderResponseDict:
        """
        Cria um novo pedido na Pagar.me.

        Args:
            order_data: Dados do pedido conforme OrderRequestDict.
                Campos obrigatórios:
                - customer ou customer_id
                - items (lista com pelo menos 1 item)
                - payments (lista com pelo menos 1 forma de pagamento)

        Returns:
            Dados do pedido criado conforme OrderResponseDict.

        Raises:
            PagarmeValidationError: Se os dados do pedido forem inválidos.
            PagarmeError: Se ocorrer outro erro na API.

        Exemplo:
            order = client.create_order({
                "customer": {
                    "name": "João Silva",
                    "email": "joao@email.com",
                    "document": "12345678909",
                    "document_type": "CPF",
                    "type": "individual",
                    "phones": {
                        "mobile_phone": {
                            "country_code": "55",
                            "area_code": "11",
                            "number": "999999999"
                        }
                    }
                },
                "items": [{
                    "amount": 10000,
                    "description": "Bilhete de Rifa",
                    "quantity": 1,
                    "code": "TICKET-001"
                }],
                "payments": [{
                    "payment_method": "pix",
                    "pix": {
                        "expires_in": 3600
                    }
                }]
            })
        """
        logger.info("Criando pedido no Pagar.me")

        response = self._request("POST", "/orders", data=order_data)

        logger.info(f"Pedido criado com sucesso: {response.get('id')}")

        return response

    def get_order(self, order_id: str) -> OrderResponseDict:
        """
        Busca um pedido pelo ID.

        Args:
            order_id: ID do pedido no Pagar.me (formato: or_xxxxxxxxxxxxxxxx).

        Returns:
            Dados do pedido conforme OrderResponseDict.

        Raises:
            PagarmeNotFoundError: Se o pedido não for encontrado.
            PagarmeError: Se ocorrer outro erro na API.

        Exemplo:
            order = client.get_order("or_xxxxxxxxxxxxxxxx")
            print(order["status"])  # "paid", "pending", etc.
        """
        logger.info(f"Buscando pedido no Pagar.me: {order_id}")

        response = self._request("GET", f"/orders/{order_id}")

        logger.debug(f"Pedido encontrado: {response.get('id')} - {response.get('status')}")

        return response
