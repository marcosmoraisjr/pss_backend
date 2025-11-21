# app_core/urls.py
from django.urls import path
# Removidas: from .views import avatar, avatar_me
from app_dashboard.views import admin_dashboard_metrics

urlpatterns = [
    # Removidas:
    # path("avatar/me/", avatar_me, name="core-avatar-me"),
    # path("avatar/<int:user_id>/", avatar, name="core-avatar"),
    path("dashboard-metrics/", admin_dashboard_metrics, name="admin-dashboard-metrics"),
]