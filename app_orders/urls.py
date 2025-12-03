from rest_framework.routers import DefaultRouter

from .views import OrderViewSet

router = DefaultRouter()
router.trailing_slash = "/?"  # allow with or without trailing slash
router.register("orders", OrderViewSet, basename="order")

urlpatterns = router.urls
