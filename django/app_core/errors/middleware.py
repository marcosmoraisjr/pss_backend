from django.http import JsonResponse


class GlobalErrorMiddleware:
    """
    Captura erros do Django que não passam pelo DRF.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)

            if response.status_code == 404:
                return JsonResponse(
                    {
                        "error": "Not Found",
                        "message": "Rota não encontrada",
                        "statusCode": 404,
                        "details": {
                            "issues": None,
                            "method": request.method,
                            "url": request.get_full_path(),
                        }
                    },
                    status=404
                )

            return response

        except Exception as exc:
            return JsonResponse(
                {
                    "error": "Erro do Servidor Interno",
                    "message": "Falha na formatação da resposta do servidor",
                    "statusCode": 500,
                    "details": {
                        "issues": str(exc),
                        "method": request.method,
                        "url": request.get_full_path(),
                    }
                },
                status=500
            )
