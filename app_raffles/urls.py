#app_rafles/urls.py
from rest_framework.routers import DefaultRouter

from .views import RaffleViewSet

router = DefaultRouter()
router.trailing_slash = "/?"  # allow with or without trailing slash
router.register("raffles", RaffleViewSet, basename="raffle")

urlpatterns = router.urls
