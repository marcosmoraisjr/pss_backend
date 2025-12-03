from typing import Any, Optional

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status as drf_status

from .http_errors import DEFAULT_ERROR_MESSAGES, HttpError


def custom_exception_handler(exc: Exception, context: dict) -> Response:
    """
    Deixa todas as respostas de erro no formato:
    {
        "statusCode": number,
        "error": string,
        "message": string,
        "code": string | null,
        "details": { method, path } | qualquer coisa que você passar
    }
    """
    response = exception_handler(exc, context)

    if isinstance(exc, HttpError) and response is not None:
        data: dict[str, Any] = dict(exc.detail)

        combined = _stringify_messages(data.get("details"))
        if combined:
            data["message"] = combined

        if data.get("details") is None:
            data["details"] = _default_details_from_context(context)

        response.data = data
        return response

    if response is not None:
        status_code = response.status_code
        default_error = DEFAULT_ERROR_MESSAGES.get(status_code, "Error")
        raw_data: Any = response.data

        if isinstance(raw_data, dict):
            message = (
                raw_data.get("message")
                or raw_data.get("detail")
                or default_error
            )
        else:
            message = str(raw_data)

        response.data = {
            "statusCode": status_code,
            "error": default_error,
            "message": message,
            "code": getattr(exc, "default_code", None),
            "details": _default_details_from_context(context),
        }
        return response

    return Response(
        {
            "statusCode": drf_status.HTTP_500_INTERNAL_SERVER_ERROR,
            "error": DEFAULT_ERROR_MESSAGES[500],
            "message": "Erro interno no servidor.",
            "code": "internal_error",
            "details": _default_details_from_context(context),
        },
        status=drf_status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def _default_details_from_context(context: dict) -> Optional[dict]:
    request: Optional[Request] = context.get("request")  # type: ignore
    if request is None:
        return None

    try:
        path = request.get_full_path()
    except Exception:
        path = getattr(request, "path", "")

    return {
        "method": request.method,
        "path": path,
    }


def _stringify_messages(details: Any) -> Optional[str]:
    if details is None:
        return None

    messages: list[str] = []

    def walk(obj: Any) -> None:
        if obj is None:
            return
        if isinstance(obj, str):
            messages.append(obj)
            return
        if isinstance(obj, dict):
            for val in obj.values():
                walk(val)
            return
        if isinstance(obj, (list, tuple, set)):
            for val in obj:
                walk(val)
            return
        messages.append(str(obj))

    walk(details)
    if not messages:
        return None
    # Remove duplicates while keeping order
    seen = set()
    uniq = []
    for msg in messages:
        if msg in seen:
            continue
        seen.add(msg)
        uniq.append(msg)
    return ", ".join(uniq)
