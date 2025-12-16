from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import exceptions

class CsrfExemptSessionAuthentication(SessionAuthentication):
    def enforce_csrf(self, request):
        return

class CompositeAuthentication(BaseAuthentication):
    
    def authenticate(self, request):
        jwt_auth = JWTAuthentication()
        session_auth = CsrfExemptSessionAuthentication()
        
        try:
            jwt_ret = jwt_auth.authenticate(request) 
        except Exception:
            jwt_ret = None

        if jwt_ret is not None:
            return jwt_ret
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

class DefaultAuthMixin:
    authentication_classes = [CompositeAuthentication]
    permission_classes = [IsAuthenticated]