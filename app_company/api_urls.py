# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import CompanyMetricsViewSet

router = DefaultRouter()
router.register(r"", CompanyMetricsViewSet, basename="company-dados")
urlpatterns = router.urls
