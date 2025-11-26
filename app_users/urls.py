# app_users/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from . import views

app_name = "app_users"

router = DefaultRouter()

# Registra os ViewSets (presume que app_users.views define UserViewSet e GroupViewSet)
router.register(r"users", views.UserViewSet, basename="users")
router.register(r"groups", views.GroupViewSet, basename="groups")

urlpatterns = [
    path("", include(router.urls)),
]