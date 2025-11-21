# app_raffles/tests.py

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase, APIClient
from .models import Raffle, RaffleNumber  # Importe todos os modelos necessários

# Assumindo que o seu modelo de usuário está acessível
User = get_user_model()

# ----------------------------------------------------------------------------- 
# Testes do Modelo
# ----------------------------------------------------------------------------- 

class RaffleModelTest(TestCase):
    """Testa a lógica e as propriedades do modelo Raffle."""
    
    def setUp(self):
        """Prepara um usuário e dados básicos para os testes."""
        # Cria um usuário de teste
        self.user = User.objects.create_user(username='testuser', password='password')
        self.raffle_data = {
            'created_by': self.user,
            'title': 'Test Raffle',
            'number_min': 1,
            'number_max': 9999, # 4 digitos
            'ticket_price': 10.50,
            'status': Raffle.Status.ATIVA,
            'end_date': timezone.now() + timezone.timedelta(days=7),
        }

    def test_raffle_creation(self):
        """Verifica se um objeto Raffle é criado corretamente."""
        raffle = Raffle.objects.create(**self.raffle_data)
        
        # Asserção 1: Verifica o título
        self.assertEqual(raffle.title, 'Test Raffle', 
                         msg="Falha ao criar o Raffle: Título incorreto.")
        # Asserção 2: Verifica a contagem
        self.assertTrue(Raffle.objects.count() == 1, 
                        msg="Falha ao criar o Raffle: Objeto não foi salvo no BD.")

    def test_format_number_with_padding(self):
        """Verifica se o método format_number preenche com zeros corretamente."""
        raffle = Raffle.objects.create(**self.raffle_data) 
        
        # O número máximo é 9999 (4 dígitos), o 'digits' implícito deve ser 4
        # Espera-se que 1 seja formatado como "0001"
        formatted_num_1 = raffle.format_number(1)
        self.assertEqual(formatted_num_1, "0001", 
                         msg=f"Falha em format_number: Esperado '0001', recebido '{formatted_num_1}'.")
        
        # Espera-se que 100 seja formatado como "0100"
        formatted_num_100 = raffle.format_number(100)
        self.assertEqual(formatted_num_100, "0100",
                         msg=f"Falha em format_number: Esperado '0100', recebido '{formatted_num_100}'.")
# ----------------------------------------------------------------------------- 
# Testes da API (ViewSets)
# ----------------------------------------------------------------------------- 

class RaffleAPITest(APITestCase):
    """Testa o endpoint customizado 'list_nearest' do RaffleViewSet."""
    
    def setUp(self):
        """Configura o cliente e cria dados de teste para a API."""
        self.user = User.objects.create_user(username='apiuser', password='apipassword')
        self.client = APIClient()
        # Força autenticação para simular um usuário logado
        self.client.force_authenticate(user=self.user)
        # Assume que o nome da URL é 'raffles_api:raffles-list-nearest' (baseado em urls.py e views.py)
        self.nearest_url = reverse('raffles_api:raffles-list-nearest') 
        
        # Rifa 1: Mais próxima (deve ser a primeira)
        self.raffle1 = Raffle.objects.create(
            created_by=self.user,
            title='Rifa Mais Proxima',
            number_min=1, number_max=100, ticket_price=10.00,
            status=Raffle.Status.ATIVA,
            end_date=timezone.now() + timezone.timedelta(days=1)
        )
        # Rifa 2: Mais distante (deve ser a segunda)
        self.raffle2 = Raffle.objects.create(
            created_by=self.user,
            title='Rifa Longe',
            number_min=1, number_max=100, ticket_price=10.00,
            status=Raffle.Status.ATIVA,
            end_date=timezone.now() + timezone.timedelta(days=30)
        )
        # Rifa 3: Encerrada (não deve aparecer na lista de 'nearest')
        self.raffle3 = Raffle.objects.create(
            created_by=self.user,
            title='Rifa Encerrada',
            number_min=1, number_max=100, ticket_price=10.00,
            status=Raffle.Status.ENCERRADA,
            end_date=timezone.now() + timezone.timedelta(days=5)
        )

    def test_list_nearest_success_and_ordering(self):
        """Verifica se o endpoint retorna 200 OK e se a ordem por end_date está correta."""
        response = self.client.get(self.nearest_url, format='json')
        
        # Verifica se a requisição foi bem sucedida
        self.assertEqual(response.status_code, status.HTTP_200_OK, 
                         msg=f"Falha na API (list_nearest): Status esperado 200, recebido {response.status_code}")
        
        nearest_raffles = response.data.get('nearest_raffles', [])
        
        # Verifica se apenas rifas ATIVAS foram retornadas
        self.assertEqual(len(nearest_raffles), 2, 
                         msg=f"Falha na API (list_nearest): Esperado 2 rifas ativas, encontrado {len(nearest_raffles)}")
        
        # Verifica se a ordenação está por data mais próxima (raffle1 deve vir antes de raffle2)
        self.assertEqual(nearest_raffles[0]['title'], 'Rifa Mais Proxima',
                         msg="Falha na API (list_nearest): Erro de ordenação. Esperado 'Rifa Mais Proxima' em primeiro.")

    def test_list_nearest_unauthenticated(self):
        """Verifica se um usuário não autenticado é impedido de acessar (401)."""
        client = APIClient() # Cliente sem autenticação
        response = client.get(self.nearest_url, format='json')
        
        # Assumindo que o endpoint requer autenticação (401 Unauthorized)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED,
                         msg="Falha na API (list_nearest): Acesso não autorizado permitido. Esperado 401.")
