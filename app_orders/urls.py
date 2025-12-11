from rest_framework.routers import DefaultRouter

from .views import OrderViewSet, OrderPaymentViewSet

router = DefaultRouter()
router.register("orders", OrderViewSet, basename="order")
router.register("payments", OrderPaymentViewSet, basename="payment")

urlpatterns = router.urls
