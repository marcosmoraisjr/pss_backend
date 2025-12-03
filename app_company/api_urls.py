# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import CompanyMetricsViewSet

router = DefaultRouter()
# usa prefixo "company" para ficar consistente com o padrão do app_metrics:
# -> /api/v1/company/id-whatsapp/
# -> /api/v1/company/all-fields/
router.register(r"company", CompanyMetricsViewSet, basename="company-metrics")

urlpatterns = router.urls
