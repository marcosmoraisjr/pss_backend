# app_users/urls.py — rotas com DefaultRouter (DRF) e rotas personalizadas
from django.urls import path, include
from rest_framework.routers import DefaultRouter
# Importa as classes de view
from .views import GroupViewSet, UserViewSet

# Cria um DefaultRouter para registrar as ViewSets da API
router = DefaultRouter()

# Registra as rotas para o CRUD de usuários e grupos
router.register(r"users", UserViewSet, basename="user")
router.register(r"groups", GroupViewSet, basename="group")

# O padrão de URL principal para este app
urlpatterns = [
    # 1. Rotas geradas pelo DefaultRouter
    path("", include(router.urls)),
]
