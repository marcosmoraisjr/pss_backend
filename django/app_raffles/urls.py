# app_raffles/urls.py
from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import RaffleViewSet, RaffleNumberViewSet

app_name = "raffles_api"

router = DefaultRouter()
router.register("raffles", RaffleViewSet, basename="raffles")
router.register("numbers", RaffleNumberViewSet, basename="numbers")

urlpatterns = [
    path("", include(router.urls)),
]
