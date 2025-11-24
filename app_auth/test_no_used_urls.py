# app_auth/test_no_used_urls.py
"""
Adapter simples para permitir `include('app_auth.test_no_used_urls')`
Esse arquivo reexporta as urlpatterns de app_auth.urls
"""

from . import urls as _u

# apenas reexporta (útil para imports antigos)
urlpatterns = getattr(_u, "urlpatterns", [])
