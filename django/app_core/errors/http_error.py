from rest_framework.exceptions import APIException


class httpError(APIException):
    """
    Classe base de erro.
    """
    default_error_messages = {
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

    def __init__(self, status_code: int, message: str, code: str = None, details=None):
        super().__init__(message)
        self.status_code = status_code
        self.error = self.default_error_messages.get(status_code, "Error")
        self.code = code
        self.details = details

    @staticmethod
    def bad_request(message, code=None, details=None):
        return httpError(400, message, code, details)

    @staticmethod
    def unauthorized(message, code=None, details=None):
        return httpError(401, message, code, details)

    @staticmethod
    def forbidden(message, code=None, details=None):
        return httpError(403, message, code, details)

    @staticmethod
    def not_found(message, code=None, details=None):
        return httpError(404, message, code, details)

    @staticmethod
    def conflict(message, code=None, details=None):
        return httpError(409, message, code, details)

    @staticmethod
    def unprocessable(message, code=None, details=None):
        return httpError(422, message, code, details)

    @staticmethod
    def internal(message, code=None, details=None):
        return httpError(500, message, code, details)

    @staticmethod
    def too_many_requests(message, code=None, details=None):
        return httpError(429, message, code, details)
