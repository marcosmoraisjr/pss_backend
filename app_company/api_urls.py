# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import (
    CompanyAllFieldsViewSet,
    CompanyLogoViewSet,
    CompanyIdWhatsappViewSet,
    CompanyIdCNPJViewSet,
)

router = DefaultRouter()
router.register(r"all-fields", CompanyAllFieldsViewSet, basename="company-allfields")
router.register(r"id-logo", CompanyLogoViewSet, basename="company-id-logo")
router.register(r"id-whatsapp", CompanyIdWhatsappViewSet, basename="company-id-whatsapp")
router.register(r"id-cnpj", CompanyIdCNPJViewSet, basename="company-id-cnpj")

urlpatterns = router.urls
