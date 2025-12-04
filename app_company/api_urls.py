# app_company/api_urls.py
from rest_framework.routers import DefaultRouter
from .api_views import CompanyProfileViewSet

router = DefaultRouter()
router.register(r"", CompanyProfileViewSet, basename="company-profile")
urlpatterns = router.urls