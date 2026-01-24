#app_rafles/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import RaffleViewSet, serve_raffle_image

router = DefaultRouter()
router.trailing_slash = "/?"  # allow with or without trailing slash
router.register("raffles", RaffleViewSet, basename="raffle")

urlpatterns = [
    path(
        "raffles/<uuid:raffle_id>/images/<uuid:image_id>/file/",
        serve_raffle_image,
        name="raffleimage-file"
    ),
] + router.urls
