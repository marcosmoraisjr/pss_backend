from typing import Any, Optional, Dict

from rest_framework.exceptions import APIException
from rest_framework import status as drf_status

DEFAULT_ERROR_MESSAGES: Dict[int, str] = {
    400: "Bad Request",
    401: "Unauthorized",
    402: "Payment Required",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    409: "Conflict",
    410: "Gone",
    415: "Unsupported Media Type",
    422: "Unprocessable Entity",
    429: "Too Many Requests",
    500: "Internal Server Error",
    501: "Not Implemented",
    502: "Bad Gateway",
    503: "Service Unavailable",
    504: "Gateway Timeout",
}


class HttpError(APIException):
    def __init__(
        self,
        *,
        status_code: int,
        message: str,
        error: Optional[str] = None,
        code: Optional[str] = None,
        details: Any = None,
    ) -> None:
        if status_code < 100 or status_code > 599:
            raise ValueError("status_code inválido")

        self.status_code = status_code
        self.default_code = code or "error"

        self.detail = {
            "statusCode": status_code,
            "error": error or DEFAULT_ERROR_MESSAGES.get(status_code, "Error"),
            "message": message,
            "code": code,
            "details": details,
        }

    @classmethod
    def bad_request(cls, message: str, **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_400_BAD_REQUEST, message=message, **kwargs)

    @classmethod
    def unauthorized(cls, message: str, **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_401_UNAUTHORIZED, message=message, **kwargs)

    @classmethod
    def forbidden(cls, message: str, **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_403_FORBIDDEN, message=message, **kwargs)

    @classmethod
    def not_found(cls, message: str, **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_404_NOT_FOUND, message=message, **kwargs)

    @classmethod
    def conflict(cls, message: str, **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_409_CONFLICT, message=message, **kwargs)

    @classmethod
    def unprocessable_entity(cls, message: str, **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_422_UNPROCESSABLE_ENTITY, message=message, **kwargs)

    @classmethod
    def internal(cls, message: str = "Erro interno no servidor", **kwargs: Any) -> "HttpError":
        return cls(status_code=drf_status.HTTP_500_INTERNAL_SERVER_ERROR, message=message, **kwargs)
