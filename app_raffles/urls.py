# app_raffles/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RaffleViewSet, hello

router = DefaultRouter()
router.register(r"raffles", RaffleViewSet, basename="raffle")

urlpatterns = [
    path("hello/", hello, name="hello"),
    path("", include(router.urls)),
]
