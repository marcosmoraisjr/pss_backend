# app_auth/tests/test_auth_endpoints.py

import pytest
from django.urls import reverse
from app_users.models import UserProfile

# Use 'django_db' para acessar o banco de dados (necessário para criar o usuário)
@pytest.mark.django_db
class TestAuthEndpoints:
    
    # 1. Preparação: Cria um usuário para testes
    @pytest.fixture
    def user_data(self):
        return {
            "email": "teste@exemplo.com",
            "password": "senhaSegura123",
            "first_name": "Teste",
            "last_name": "User",
            "cpf": "12345678901",
        }

    @pytest.fixture
    def api_user(self, user_data, django_user_model):
        """Cria um usuário ativo no banco de dados."""
        data = user_data.copy()
        cpf = data.pop("cpf")
        user = django_user_model.objects.create_user(**data)
        UserProfile.objects.create(user=user, cpf=cpf)
        return user

    
    # --- Teste de Registro (POST /auth/register/) ---
    def test_register_new_user_success(self, client, user_data):
        """ Testa o cadastro de um novo usuário com retorno de token """
        url = reverse("auth-register") # Rota: /auth/register/ (name="auth-register")
        
        # Remove a senha para simular o POST
        data = user_data.copy()
        
        response = client.post(url, data, format="json")
        
        assert response.status_code == 201
        assert "access" in response.data
        assert "access_expires_at" in response.data
        assert "refresh" not in response.data
        assert "user" in response.data
        assert response.data["user"]["email"] == user_data["email"]

    # --- Teste de Login (POST /auth/login/) ---
    def test_login_and_get_tokens_success(self, client, user_data, api_user):
        """ Testa a obtenção de Access Token """
        url = reverse("auth-login")  # Rota: /auth/login/ (name="auth-login")
        data = {
            "email": user_data["email"],
            "password": user_data["password"]
        }
        
        response = client.post(url, data, format="json")
        
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" not in response.data
        return response.data["access"]

    # --- Teste de Verificação (POST /auth/token/verify/) ---
    def test_verify_token_success(self, client, user_data, api_user):
        """ Testa se um Access Token é válido """
        access_token = self.test_login_and_get_tokens_success(client, user_data, api_user)

        url = reverse("auth-verify")  # Rota: /auth/verify/ (name="auth-verify")
        data = {"token": access_token}

        response = client.post(url, data, format="json")
        
        assert response.status_code == 200
