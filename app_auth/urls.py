from rest_framework.routers import DefaultRouter

from .views import AuthViewSet

router = DefaultRouter()
router.trailing_slash = "/?" 
router.register("auth", AuthViewSet, basename="auth")

urlpatterns = router.urls
