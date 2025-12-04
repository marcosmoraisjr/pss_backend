# app_company/api_urls.py - CORRIGIDO
from rest_framework.routers import DefaultRouter
from .api_views import (
    #CompanyProfileViewSet,
    CompanyAllFieldsViewSet,
    CompanyLogoViewSet,
    CompanyIdWhatsappViewSet,
    CompanyIdCNPJViewSet,
)

router = DefaultRouter()

# Rota anterior (Comentei conforme sua anotação)
# router.register(r"", CompanyProfileViewSet, basename="company-profile")

# Novas rotas corrigidas:
# O prefixo base é agora apenas o nome da funcionalidade.
# O roteador DRF cuida de adicionar / e /{pk}/.
router.register(r"all-fields", CompanyAllFieldsViewSet, basename="company-allfields")
router.register(r"id-logo", CompanyLogoViewSet, basename="company-id-logo")
router.register(r"id-whatsapp", CompanyIdWhatsappViewSet, basename="company-id-whatsapp")
router.register(r"id-cnpj", CompanyIdCNPJViewSet, basename="company-id-cnpj")

urlpatterns = router.urls