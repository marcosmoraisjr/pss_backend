# app_tests_csrf/urls.py
from django.urls import path
from .views import test_csrf_endpoint

app_name = "app_tests_csrf"

urlpatterns = [
    path("test-csrf-endpoint/", test_csrf_endpoint, name="test_csrf_endpoint"),
]
