# app_users/tests.py

from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from .models import User
from .serializers import UserSerializer

User = get_user_model()


# =====================================================================
# FUNÇÕES AUXILIARES PARA CRIAÇÃO DE DADOS
# =====================================================================

def _create_user(username, password, is_staff=False):
    suffix = username.replace("@", "_").replace(".", "_")
    return User.objects.create_user(
        email=f"{username}@test.com",
        name=username,
        cpf=f"000000000{len(username):02d}{suffix[:2]}",
        phone=f"+5555{len(username):04d}",
        password=password,
        is_staff=is_staff,
    )


# TESTES DE SERIALIZERS
# =====================================================================

class UserSerializerTests(APITestCase):
    """Testa o UserSerializer."""

    def test_create_user_hashes_password(self):
        """O método create deve hashear a senha."""
        data = {
            'email': 'newuser@test.com',
            'name': 'New User',
            'cpf': '12345678901',
            'phone': '+5511999998888',
            'password': 'testpassword',
        }
        serializer = UserSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        user = serializer.save()

        # Verifica se o usuário foi criado e a senha hasheada
        self.assertIsInstance(user, User)
        self.assertTrue(user.check_password('testpassword'))
        self.assertNotEqual(user.password, 'testpassword')

    def test_update_user_hashes_new_password(self):
        """O método update deve hashear uma nova senha, se fornecida."""
        user = _create_user('olduser', 'oldpassword')
        
        data = {
            'email': 'olduser_updated@test.com',
            'name': 'Old User Updated',
            'cpf': '99988877766',
            'phone': '+5511999997777',
            'password': 'newpassword123',
        }
        serializer = UserSerializer(instance=user, data=data, partial=True)
        self.assertTrue(serializer.is_valid())
        updated_user = serializer.save()

        # Verifica se a senha foi atualizada e hasheada
        self.assertTrue(updated_user.check_password('newpassword123'))
        self.assertFalse(updated_user.check_password('oldpassword'))
        self.assertEqual(updated_user.email, 'olduser_updated@test.com')


# =====================================================================
# TESTES DE VIEWSETS (API CRUD)
# =====================================================================

class UserGroupAPITests(APITestCase):
    """Testa o acesso à API para User e Group."""

    def setUp(self):
        self.admin_user = _create_user('admin', 'adminpass', is_staff=True)
        self.regular_user = _create_user('regular', 'regularpass')
        self.client = APIClient()
        self.user_list_url = reverse('user-list')
        self.group_list_url = reverse('group-list')
        
    # --- Testes de Autenticação/Permissão ---

    def test_unauthenticated_access_is_denied(self):
        """Acesso não autenticado deve ser negado."""
        response = self.client.get(self.user_list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_authenticated_user_can_access_user_list(self):
        """Usuário autenticado deve poder listar usuários."""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(self.user_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Deve ter pelo menos 2 usuários na lista
        self.assertEqual(len(response.data), 2)
        
    # --- Testes de CRUD de Usuários ---

    def test_create_user_via_api(self):
        """Deve ser possível criar um usuário via POST na API."""
        self.client.force_authenticate(user=self.admin_user)
        new_user_data = {
            'email': 'api@test.com',
            'name': 'API User',
            'cpf': '32165498700',
            'phone': '+5511977776666',
            'password': 'apipassword',
        }
        response = self.client.post(self.user_list_url, new_user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 3)
        created_user = User.objects.get(email='api@test.com')
        self.assertTrue(created_user.check_password('apipassword'))
        # Senha não deve ser retornada na resposta
        self.assertNotIn('password', response.data)

    def test_retrieve_user(self):
        """Deve ser possível recuperar um usuário por ID."""
        self.client.force_authenticate(user=self.regular_user)
        url = reverse('user-detail', args=[self.admin_user.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'admin@test.com')
        
    # --- Testes de CRUD de Grupos ---
    
    def test_list_groups(self):
        """Usuário autenticado deve poder listar grupos."""
        # Cria um grupo de teste
        Group.objects.create(name='Developers')
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(self.group_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'Developers')

        # Asserções seguem iguais
