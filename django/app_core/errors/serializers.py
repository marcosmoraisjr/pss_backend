from rest_framework import serializers


class ErrorDetailsSerializer(serializers.Serializer):
    issues = serializers.JSONField(
        required=False,
        help_text="Lista ou objeto com detalhes específicos do erro (ex: campos inválidos).",
    )
    method = serializers.CharField(
        required=False,
        allow_null=True,
        help_text="Método HTTP usado na requisição (GET, POST, etc.).",
    )
    url = serializers.CharField(
        required=False,
        allow_null=True,
        help_text="URL completa chamada pelo cliente.",
    )


class ErrorResponseSerializer(serializers.Serializer):
    error = serializers.CharField(
        help_text="Nome ou tipo do erro (ex: ValidationError, Bad Request, etc.)."
    )
    message = serializers.CharField(
        help_text="Mensagem principal explicando o erro."
    )
    statusCode = serializers.IntegerField(
        help_text="Código HTTP associado ao erro."
    )
    details = ErrorDetailsSerializer(
        required=False,
        help_text="Objeto com detalhes adicionais sobre o erro."
    )
