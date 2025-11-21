from rest_framework.views import exception_handler
from rest_framework.response import Response

from .http_error import httpError
from .formatters import format_validation_errors


def drf_exception_handler(exc, context):
    response = exception_handler(exc, context)

    request = context.get("request")
    method = request.method if request else None
    url = request.get_full_path() if request else None

    if isinstance(exc, httpError):
        return Response(
            {
                "error": exc.error,
                "message": str(exc.detail),
                "statusCode": exc.status_code,
                "details": {
                    "issues": exc.details,
                    "method": method,
                    "url": url
                }
            },
            status=exc.status_code
        )

    if response is not None:

        if response.status_code == 400 and isinstance(exc.detail, dict):
            issues = format_validation_errors(response.data)
        else:
            issues = response.data

        return Response(
            {
                "error": exc.__class__.__name__,
                "message": (
                    "Erro de validação" if response.status_code == 400 else str(exc)
                ),
                "statusCode": response.status_code,
                "details": {
                    "issues": issues,
                    "method": method,
                    "url": url
                }
            },
            status=response.status_code
        )

    # Qualquer erro inesperado 
    return Response(
        {
            "error": "Erro do Servidor Interno",
            "message": "Falha na formatação da resposta do servidor",
            "statusCode": 500,
            "details": {
                "issues": getattr(exc, "args", []),
                "method": method,
                "url": url
            }
        },
        status=500
    )
