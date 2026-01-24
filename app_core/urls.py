# app_core/urls.py
from django.urls import path
from .views import admin_dashboard_metrics

urlpatterns = [
    path("dashboard-metrics/", admin_dashboard_metrics, name="admin-dashboard-metrics"),
]