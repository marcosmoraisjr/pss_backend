from django.urls import path
from .views import LogoutView, MeView, RegisterView
from .views_jwt import (
    SwaggerTokenObtainPairView,
    SwaggerTokenRefreshView,
    SwaggerTokenVerifyView,
)

urlpatterns = [
    path("auth/login/", SwaggerTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", SwaggerTokenRefreshView.as_view(), name="token_refresh"),
    path("auth/token/verify/", SwaggerTokenVerifyView.as_view(), name="token_verify"),
    path("auth/me/", MeView.as_view(), name="auth_me"),
    path("auth/logout/", LogoutView.as_view(), name="auth_logout"),
    path("auth/register/", RegisterView.as_view(), name="auth_register"),
]
