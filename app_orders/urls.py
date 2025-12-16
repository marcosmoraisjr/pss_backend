from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import OrderViewSet, OrderPaymentViewSet, PagarmeWebhookView

router = DefaultRouter()
router.register("orders", OrderViewSet, basename="order")
router.register("payments", OrderPaymentViewSet, basename="payment")

urlpatterns = [
    path("webhooks/pagarme/", PagarmeWebhookView.as_view(), name="pagarme-webhook"),
] + router.urls
