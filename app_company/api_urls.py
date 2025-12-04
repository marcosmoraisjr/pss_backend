# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import CompanyMetricsViewSet

router = DefaultRouter()
# registramos vazio — o include no app/urls.py será /api/v1/company/
router.register(r"", CompanyMetricsViewSet, basename="company-metrics")

urlpatterns = router.urls
