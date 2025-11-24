# app_auth/auth.py
"""
Autenticação composta do projeto: JWT → Session.
(Versão com correção de importação circular)
"""

from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import exceptions

class CsrfExemptSessionAuthentication(SessionAuthentication):
    """
    Variante de SessionAuthentication que NÃO força verificação CSRF.
    """
    def enforce_csrf(self, request):
        return

class CompositeAuthentication:
    """
    Implementa a interface de autenticação do DRF: Tenta JWT → Tenta Session.
    As instâncias são criadas dentro de authenticate() para evitar o erro de inicialização.
    """
    
    def authenticate(self, request):
        jwt_auth = JWTAuthentication()
        session_auth = CsrfExemptSessionAuthentication()
        
        # 1. Tenta JWT
        try:
            jwt_ret = jwt_auth.authenticate(request) 
        except Exception:
            jwt_ret = None

        if jwt_ret is not None:
            return jwt_ret

        # 2. Tenta sessão (sem CSRF)
        try:
            session_ret = session_auth.authenticate(request)
        except Exception:
            session_ret = None

        return session_ret

    def authenticate_header(self, request):
        try:
            return JWTAuthentication().authenticate_header(request)
        except Exception:
            return 'Bearer'

# Mixin para views/viewsets
class DefaultAuthMixin:
    """ Mixin que aplica CompositeAuthentication e IsAuthenticated por padrão. """
    authentication_classes = [CompositeAuthentication]
    permission_classes = [IsAuthenticated]