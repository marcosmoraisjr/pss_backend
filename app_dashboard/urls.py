# app_dashboard/urls.py
from django.urls import path 
from . import views

app_name = "app_dashboard"

urlpatterns = [
    path("", views.admin_dashboard_view, name="admin_dashboard"),
    path("metrics/", views.admin_dashboard_metrics, name="admin_dashboard_metrics"),
]
