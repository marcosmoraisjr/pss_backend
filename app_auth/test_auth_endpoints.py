# app_auth/tests/test_auth_endpoints.py

import pytest
from django.urls import reverse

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
        }

    @pytest.fixture
    def api_user(self, user_data, django_user_model):
        """Cria um usuário ativo no banco de dados."""
        return django_user_model.objects.create_user(**user_data)


    # --- Teste de Registro (POST /auth/register/) ---
    def test_register_new_user_success(self, client, user_data):
        """ Testa o cadastro de um novo usuário """
        url = reverse("register") # Rota: /auth/register/ (name="register")

        # Remove a senha para simular o POST
        data = user_data.copy()

        response = client.post(url, data, format="json")

        assert response.status_code == 201
        assert "email" in response.data
        assert response.data["email"] == user_data["email"]

    # --- Teste de Login (POST /auth/login/) ---
    def test_login_and_get_access_token_success(self, client, user_data, api_user):
        """ Testa a obtenção do Access Token """
        url = reverse("token_obtain_pair") # Rota: /auth/login/ (name="token_obtain_pair")
        data = {
            "email": user_data["email"],
            "password": user_data["password"]
        }

        response = client.post(url, data, format="json")

        assert response.status_code == 200
        assert "access" in response.data
        assert "access_expires_at" in response.data
        return response.data["access"] # Retorna para uso em outros testes

    # --- Teste de Verificação (POST /auth/token/verify/) ---
    def test_verify_token_success(self, client, user_data, api_user):
        """ Testa se um Access Token é válido """
        # Primeiro, faz login para obter o access token
        access_token = self.test_login_and_get_access_token_success(client, user_data, api_user)

        url = reverse("token_verify") # Rota: /auth/token/verify/ (name="token_verify")
        data = {"token": access_token}

        response = client.post(url, data, format="json")

        assert response.status_code == 200