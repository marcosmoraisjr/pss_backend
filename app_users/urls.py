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
    # Endpoints padrão do ViewSet: /users/, /users/{pk}/, /groups/, /groups/{pk}/
    path("", include(router.urls)),

    # Endpoints extras de avatar/me — nomes exatos usados pelo admin/jazzmin
    path("avatar/me/", views.UsersAvatarMeView.as_view(), name="users-avatar-me"),
    path("avatar/<int:user_id>/", views.UsersAvatarView.as_view(), name="users-avatar"),
    path("me/", views.UsersMeView.as_view(), name="users-me"),
]