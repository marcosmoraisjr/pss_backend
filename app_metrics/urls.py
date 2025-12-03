from rest_framework.routers import DefaultRouter
from .views import MetricsViewSet

router = DefaultRouter()
router.register(r"", MetricsViewSet, basename="metrics")

urlpatterns = router.urls
