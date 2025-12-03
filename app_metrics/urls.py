# app_metrics/urls.py
from django.urls import path
from .views import ActiveRafflesView

urlpatterns = [
    path("active-raffles/", ActiveRafflesView.as_view(), name="metrics-active-raffles"),
]
