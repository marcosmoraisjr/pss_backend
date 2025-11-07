from django.urls import path
from .views import avatar
urlpatterns = [
    path("avatar/<int:user_id>/", avatar, name="core-avatar"),
]
