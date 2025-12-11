"""
Exceções específicas para integração com Pagar.me.
"""

from typing import Optional


class PagarmeError(Exception):
    """Exceção base para erros da integração Pagar.me."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_data: Optional[dict] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.response_data = response_data or {}
        super().__init__(self.message)

    def __str__(self) -> str:
        if self.status_code:
            return f"[{self.status_code}] {self.message}"
        return self.message


class PagarmeAuthenticationError(PagarmeError):
    """Erro de autenticação (401)."""

    pass


class PagarmeBadRequestError(PagarmeError):
    """Erro de requisição inválida (400)."""

    pass


class PagarmeNotFoundError(PagarmeError):
    """Recurso não encontrado (404)."""

    pass


class PagarmeValidationError(PagarmeError):
    """Erro de validação (422)."""

    def __init__(
        self,
        message: str,
        errors: Optional[dict] = None,
        status_code: int = 422,
        response_data: Optional[dict] = None,
    ):
        super().__init__(message, status_code, response_data)
        self.errors = errors or {}

    def get_field_errors(self) -> dict[str, list[str]]:
        """Retorna os erros por campo."""
        return self.errors


class PagarmeRateLimitError(PagarmeError):
    """Erro de limite de requisições (429)."""

    pass


class PagarmeServerError(PagarmeError):
    """Erro interno do servidor Pagar.me (5xx)."""

    pass
