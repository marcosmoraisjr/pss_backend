# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import (
    CompanyAllFieldsViewSet,
    CompanyLogoViewSet,
    CompanyWhatsappViewSet,
    CompanyCNPJViewSet,
)

router = DefaultRouter()
router.register(r"all-fields", CompanyAllFieldsViewSet, basename="company-allfields")
router.register(r"logo", CompanyLogoViewSet, basename="company-logo")
router.register(r"whatsapp", CompanyWhatsappViewSet, basename="company-whatsapp")
router.register(r"cnpj", CompanyCNPJViewSet, basename="company-cnpj")

urlpatterns = router.urls
