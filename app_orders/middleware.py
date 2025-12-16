"""
Middleware de autenticação para WebSocket.
"""

import logging
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

logger = logging.getLogger(__name__)

User = get_user_model()


@database_sync_to_async
def get_user_from_token(token_str: str):
    """
    Valida o token JWT e retorna o usuário correspondente.
    """
    try:
        token = AccessToken(token_str)
        user_id = token.get("user_id")
        if user_id:
            return User.objects.get(pk=user_id)
    except (InvalidToken, TokenError) as e:
        logger.debug(f"Token inválido: {e}")
    except User.DoesNotExist:
        logger.debug(f"Usuário não encontrado para token")
    except Exception as e:
        logger.exception(f"Erro ao validar token: {e}")

    return AnonymousUser()


class JWTAuthMiddleware(BaseMiddleware):
    """
    Middleware para autenticação JWT em conexões WebSocket.

    O token pode ser passado de duas formas:
    1. Query string: ws://host/ws/path/?token=<jwt_token>
    2. Subprotocol: Sec-WebSocket-Protocol header (para clientes que suportam)

    Exemplo de uso no frontend:
    ```javascript
    const token = 'seu_jwt_token';
    const ws = new WebSocket(`ws://localhost:8000/ws/orders/123/?token=${token}`);
    ```
    """

    async def __call__(self, scope, receive, send):
        # Extrai token da query string
        query_string = scope.get("query_string", b"").decode()
        query_params = parse_qs(query_string)
        token_list = query_params.get("token", [])

        if token_list:
            token = token_list[0]
            scope["user"] = await get_user_from_token(token)
            logger.debug(f"WebSocket auth: user={scope['user']}")
        else:
            # Tenta extrair do header (subprotocol)
            headers = dict(scope.get("headers", []))
            auth_header = headers.get(b"authorization", b"").decode()

            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
                scope["user"] = await get_user_from_token(token)
                logger.debug(f"WebSocket auth via header: user={scope['user']}")
            else:
                scope["user"] = AnonymousUser()
                logger.debug("WebSocket: nenhum token fornecido")

        return await super().__call__(scope, receive, send)
