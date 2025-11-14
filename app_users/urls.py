# app_users/urls.py — rotas com DefaultRouter (DRF)
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, GroupViewSet

# Importa os ViewSets (classes de views do DRF)
# ATENÇÃO: É necessário que esta ViewSet esteja definida em app_users/views.py
from app_users.views import UserViewSet

# Cria um DefaultRouter para registrar as ViewSets da API
router = DefaultRouter()

# Registra a rota para o CRUD de usuários
# O prefixo será 'users', resultando em: /api/v1/users/
router.register(r"users", UserViewSet, basename="user")
router.register(r"groups", GroupViewSet, basename="group")

# O padrão de URL principal para este app será apenas as rotas definidas pelo router.
# No app/urls.py, esta inclusão é feita sob 'api/v1/', resultando em 'api/v1/users/'
urlpatterns = [
    # Inclui todas as rotas geradas pelo router (users/, users/pk/, etc.)
    path("", include(router.urls)),
]