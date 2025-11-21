# app_auth/urls.py
from django.urls import path
from .views import (
    TokenObtainPairViewWithDocs,
    TokenRefreshViewWithDocs,
    LoginAndSetCookieView,
    MeView,
    LogoutView,
)

urlpatterns = [
    path("token/", TokenObtainPairViewWithDocs.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshViewWithDocs.as_view(), name="token_refresh"),
    path("login-set-cookie/", LoginAndSetCookieView.as_view(), name="login_set_cookie"),
    path("me/", MeView.as_view(), name="me"),
    path("logout/", LogoutView.as_view(), name="auth_logout"),
]
