from rest_framework.routers import DefaultRouter
from .api_views import (
    CompanyAllFieldsViewSet,
    CompanyLogoViewSet,
    CompanyWhatsappViewSet,
    CompanyCNPJViewSet,
)

router = DefaultRouter()
router.trailing_slash = "/?"  # allow with or without trailing slash
router.register(r"company/all-fields", CompanyAllFieldsViewSet, basename="company-allfields")
router.register(r"company/logo", CompanyLogoViewSet, basename="company-logo")
router.register(r"company/whatsapp", CompanyWhatsappViewSet, basename="company-whatsapp")
router.register(r"company/cnpj", CompanyCNPJViewSet, basename="company-cnpj")

urlpatterns = router.urls


