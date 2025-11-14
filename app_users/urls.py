# app_users/urls.py — rotas com DefaultRouter (DRF) e rotas personalizadas
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, GroupViewSet, user_avatar # Importações corrigidas

# Cria um DefaultRouter para registrar as ViewSets da API
router = DefaultRouter()

# Registra as rotas para o CRUD de usuários e grupos
# O prefixo será 'users', resultando em: /api/v1/users/
router.register(r"users", UserViewSet, basename="user")
router.register(r"groups", GroupViewSet, basename="group")

# O padrão de URL principal para este app
urlpatterns = [
    # 1. Rotas geradas pelo DefaultRouter (users/, groups/, etc.)
    path("", include(router.urls)),

    # 2. Rota de função personalizada para o avatar do usuário (Ex: /users/avatar/123/)
    # Esta rota é pública e não usa ViewSets do DRF, por isso é adicionada separadamente.
    path("avatar/<int:user_id>/", user_avatar, name="user_avatar"),
]