# app_auth/auth.py
"""
Autenticação composta do projeto.

Contém:
- CsrfExemptSessionAuthentication: SessionAuthentication que ignora checagem CSRF.
- CompositeAuthentication: tenta autenticação por sessão (sem CSRF) e JWT; se
  nenhuma método autenticar, LEVANTA AuthenticationFailed -> DRF retorna 401.
- DefaultAuthMixin: mixin para views que define authentication_classes = [CompositeAuthentication].

Por que:
- Evitamos BasicAuthentication (que causa prompt no navegador).
- Garantimos 401 (não 403) quando não houver credenciais.
- Mantemos JWT para clients externos e Session para admin/browser.
"""
from typing import Optional, Tuple

from rest_framework.authentication import (
    SessionAuthentication,
    BaseAuthentication,
)
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import exceptions


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """
    SessionAuthentication que ignora a verificação de CSRF.
    Use com cautela — idealmente restrito a endpoints internos / same-origin.
    """
    def enforce_csrf(self, request):
        # Não faz validação CSRF aqui — evita PermissionDenied (403) em certos fluxos.
        return


class CompositeAuthentication(BaseAuthentication):
    """
    Autenticação composta:
      1) Tenta CsrfExemptSessionAuthentication
      2) Tenta JWTAuthentication
      3) Se nenhum dos dois autenticar, levanta AuthenticationFailed (gera 401)

    Observações:
    - Não define/expõe cabeçalho 'WWW-Authenticate' (diferente do BasicAuthentication).
    - Ideal para garantir comportamento consistente entre testes e navegação via admin.
    """
    def __init__(self):
        # Instanciar os autenticação que iremos tentar, na ordem.
        self._session_auth = CsrfExemptSessionAuthentication()
        self._jwt_auth = JWTAuthentication()

    def authenticate(self, request) -> Optional[Tuple[object, object]]:
        """
        Tenta autenticar pela sessão; se não, tenta JWT.
        Retorna (user, auth) quando autenticado.
        Se não autenticado por nenhum, levanta AuthenticationFailed para forçar 401.
        """
        # 1) Sessão (cookie), sem CSRF
        try:
            result = self._session_auth.authenticate(request)
            if result is not None:
                return result
        except exceptions.AuthenticationFailed:
            # Se SessionAuthentication explicitamente falhar (por exemplo por token inválido),
            # não interrompemos — tentamos JWT a seguir.
            pass

        # 2) JWT
        try:
            result = self._jwt_auth.authenticate(request)
            if result is not None:
                return result
        except exceptions.AuthenticationFailed:
            # se JWT falhar, queremos considerar como não autenticado e provocar 401 abaixo
            pass

        # 3) Nenhum método autenticou -> forçar 401 (Authentication credentials were not provided.)
        raise exceptions.AuthenticationFailed("Authentication credentials were not provided.")


class DefaultAuthMixin:
    """
    Mixin pronto para views DRF que define nosso comportamento de autenticação:
      - CompositeAuthentication: Session (sem CSRF) + JWT; falha -> 401.
    Use nas suas views/viewsets assim:

        class MinhaView(DefaultAuthMixin, APIView):
            permission_classes = [IsAuthenticated]

    Isso evita BasicAuthentication e problemas de 403 por CSRF nos testes.
    """
    authentication_classes = [CompositeAuthentication]
