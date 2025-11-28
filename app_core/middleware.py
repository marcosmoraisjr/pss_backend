from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from rest_framework import status as drf_status

from app_core.errors.http_errors import DEFAULT_ERROR_MESSAGES


class ApiExceptionMiddleware(MiddlewareMixin):
    """
    Garante resposta JSON padrão para exceções não tratadas em /api/*.
    """
    def process_exception(self, request, exception):
        if request.path.startswith("/api/"):
            status_code = drf_status.HTTP_500_INTERNAL_SERVER_ERROR
            return JsonResponse(
                {
                    "statusCode": status_code,
                    "error": DEFAULT_ERROR_MESSAGES[status_code],
                    "message": "Erro interno no servidor.",
                    "code": "internal_error",
                    "details": None,
                },
                status=status_code,
            )

        return None


class ApiExceptionMiddleware(MiddlewareMixin):
    def __init__(self, get_response=None):
        self.get_response = get_response
        super().__init__(get_response)

    def __call__(self, request):
        response = self.get_response(request)
        return response


class DisableCSRFMiddleware(MiddlewareMixin):
    def __init__(self, get_response=None):
        self.get_response = get_response
        super().__init__(get_response)

    def __call__(self, request):
        if request.path.startswith("/api/"):
            setattr(request, "_dont_enforce_csrf_checks", True)
        return self.get_response(request)