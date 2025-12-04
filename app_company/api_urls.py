# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import (
    #CompanyProfileViewSet,
    CompanyAllFieldsViewSet,
    CompanyLogoViewSet,
    CompanyIdWhatsappViewSet,
    CompanyIdCNPJViewSet,
)

router = DefaultRouter()

# Mantém o CompanyProfileViewSet sem prefixo, o que resulta em rotas como /api/v1/all-fields/
# (devido ao @action) para as ações antigas.
#router.register(r"", CompanyProfileViewSet, basename="company-profile")

# Novas rotas registradas com o prefixo "company/"
# Isso resulta em rotas como: /api/v1/company/all-fields/, /api/v1/company/logo/{pk}/, etc.
router.register(r"company/all-fields", CompanyAllFieldsViewSet, basename="company-allfields")
router.register(r"company/logo", CompanyLogoViewSet, basename="company-logo")
router.register(r"company/id-whatsapp", CompanyIdWhatsappViewSet, basename="company-id-whatsapp")
router.register(r"company/id-cnpj", CompanyIdCNPJViewSet, basename="company-id-cnpj")

urlpatterns = router.urls