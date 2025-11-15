# app_users/tests.py

from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from io import BytesIO
from PIL import Image

from .models import Avatar
from .serializers import UserSerializer

User = get_user_model()


# =====================================================================
# FUNÇÕES AUXILIARES PARA CRIAÇÃO DE DADOS
# =====================================================================

def _create_user(username, password, is_staff=False):
    """Cria um usuário e retorna a instância."""
    return User.objects.create_user(username=username, email=f"{username}@test.com", password=password, is_staff=is_staff)

def _create_dummy_image_bytes():
    """Cria bytes de uma imagem PNG dummy 1x1."""
    img = Image.new('RGB', (1, 1), color='red')
    byte_arr = BytesIO()
    img.save(byte_arr, format='PNG')
    return byte_arr.getvalue()

# =====================================================================
# TESTES DE MODELOS E SINAIS
# =====================================================================

class AvatarSignalTests(APITestCase):
    """Testa a criação automática do modelo Avatar via signal."""

    def test_avatar_creation_on_user_post_save(self):
        """Um objeto Avatar deve ser criado automaticamente ao criar um User."""
        # Cria um usuário (dispara o post_save signal)
        user = _create_user('testuser', 'password123')
        
        # Verifica se o objeto Avatar foi criado
        self.assertTrue(hasattr(user, 'avatar'))
        self.assertIsInstance(user.avatar, Avatar)
        self.assertEqual(user.avatar.user, user)
        self.assertFalse(user.avatar.has_avatar())

    def test_avatar_property_default(self):
        """Testa a propriedade user_avatar com fallback padrão."""
        user = _create_user('testuser', 'password123')
        avatar_obj = user.avatar
        
        # Deve retornar o HTML do avatar estático padrão
        self.assertIn('<img src="/static/img/avatar_default.png"', avatar_obj.user_avatar)

    def test_avatar_property_with_image(self):
        """Testa a propriedade user_avatar com imagem no banco."""
        user = _create_user('testuser', 'password123')
        avatar_obj = user.avatar
        
        # Simula o upload de uma imagem
        dummy_bytes = _create_dummy_image_bytes()
        avatar_obj.avatar_bytes = dummy_bytes
        avatar_obj.avatar_content_type = 'image/png'
        avatar_obj.save()
        
        # Deve retornar o HTML com a URL da API /users-avatar/
        expected_url = reverse("users-avatar", args=[user.id])
        self.assertIn(f'<img src="{expected_url}"', avatar_obj.user_avatar)


# =====================================================================
# TESTES DE SERIALIZERS
# =====================================================================

class UserSerializerTests(APITestCase):
    """Testa o UserSerializer."""

    def test_create_user_hashes_password(self):
        """O método create deve hashear a senha."""
        data = {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'password': 'testpassword',
            'first_name': 'New',
            'last_name': 'User'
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
            'username': 'olduser',
            'email': 'olduser_updated@test.com',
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
            'username': 'apiuser',
            'email': 'api@test.com',
            'password': 'apipassword',
            'first_name': 'API',
            'last_name': 'User'
        }
        response = self.client.post(self.user_list_url, new_user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 3)
        created_user = User.objects.get(username='apiuser')
        self.assertTrue(created_user.check_password('apipassword'))
        # Senha não deve ser retornada na resposta
        self.assertNotIn('password', response.data)

    def test_retrieve_user(self):
        """Deve ser possível recuperar um usuário por ID."""
        self.client.force_authenticate(user=self.regular_user)
        url = reverse('user-detail', args=[self.admin_user.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'admin')
        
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

# =====================================================================
# TESTES DE VIEWS DE AVATAR (API)
# =====================================================================

class AvatarViewTests(APITestCase):
    """Testa as views UsersAvatarView e UsersAvatarMeView."""

    def setUp(self):
        self.user = _create_user('avataruser', 'pass')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.avatar_me_url = reverse('users-avatar-me')
        self.avatar_id_url = reverse('users-avatar', args=[self.user.id])
        self.dummy_bytes = _create_dummy_image_bytes()
        
    def _set_user_avatar(self):
        """Adiciona uma imagem dummy ao avatar do usuário."""
        avatar_obj = self.user.avatar
        avatar_obj.avatar_bytes = self.dummy_bytes
        avatar_obj.avatar_content_type = 'image/png'
        avatar_obj.avatar_name = 'test_avatar.png'
        avatar_obj.save()
        
    # --- Testes para /avatar/me/ ---
    
    def test_avatar_me_returns_default(self):
        """/avatar/me/ deve retornar 200 (PNG padrão) quando não há imagem no banco."""
        response = self.client.get(self.avatar_me_url)
        # O código de status 200 está correto, pois o arquivo padrão deve ser servido
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertIn('avatar_default.png', response['Content-Disposition'])
        
    def test_avatar_me_returns_user_avatar(self):
        """/avatar/me/ deve retornar a imagem do usuário quando ela existe."""
        self._set_user_avatar()
        
        response = self.client.get(self.avatar_me_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertIn('test_avatar.png', response['Content-Disposition'])
        self.assertEqual(len(response.content), len(self.dummy_bytes))

    # --- Testes para /avatar/<id>/ ---

    def test_avatar_id_returns_default(self):
        """/avatar/<id>/ deve retornar 200 (PNG padrão) quando não há imagem no banco."""
        response = self.client.get(self.avatar_id_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertIn('avatar_default.png', response['Content-Disposition'])

    def test_avatar_id_returns_user_avatar(self):
        """/avatar/<id>/ deve retornar a imagem do usuário quando ela existe."""
        self._set_user_avatar()
        
        response = self.client.get(self.avatar_id_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'image/png')
        self.assertEqual(len(response.content), len(self.dummy_bytes))
        
    def test_avatar_id_not_found(self):
        """/avatar/<id>/ deve retornar 404 se o ID do usuário não existir."""
        non_existent_id = self.user.id + 999
        url = reverse('users-avatar', args=[non_existent_id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)