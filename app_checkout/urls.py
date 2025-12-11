from django.urls import path

from .views import CheckoutCreateView, PaymentDetailView

urlpatterns = [
    path("checkout/", CheckoutCreateView.as_view(), name="checkout-create"),
    path("checkout/payments/<uuid:payment_id>/", PaymentDetailView.as_view(), name="payment-detail"),
]
