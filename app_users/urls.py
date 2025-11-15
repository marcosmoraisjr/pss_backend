# app_users/urls.py — rotas com DefaultRouter (DRF) e rotas personalizadas
from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Importa as classes de view
from .views import UserViewSet, GroupViewSet, UsersAvatarView, UsersAvatarMeView 

# Cria um DefaultRouter para registrar as ViewSets da API
router = DefaultRouter()

# Registra as rotas para o CRUD de usuários e grupos
router.register(r"users", UserViewSet, basename="user")
router.register(r"groups", GroupViewSet, basename="group")

# O padrão de URL principal para este app
urlpatterns = [
    # 1. Rotas geradas pelo DefaultRouter
    path("", include(router.urls)), 

    # 2. Rota de classe para o avatar do usuário logado (me)
    # 🚨 CORRIGIDO: Agora só existe esta rota para /avatar/me/
    path("avatar/me/", UsersAvatarMeView.as_view(), name="users-avatar-me"),
    
    # 3. Rota de classe para o avatar por ID
    path("avatar/<int:user_id>/", UsersAvatarView.as_view(), name="users-avatar"),
]