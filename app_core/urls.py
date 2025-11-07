# app_core/urls.py
from django.urls import path
from .views import avatar, avatar_me

urlpatterns = [
    path("avatar/<int:user_id>/", avatar, name="core-avatar"),
    path("avatar/me/", avatar_me, name="core-avatar-me"),
]
