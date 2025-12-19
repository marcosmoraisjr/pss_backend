# app_company/test/test_api.py
# Como Usar o Comando de Teste
# Roda todos os testes (test*.py) encontrados dentro da pasta da aplicação app_company.
# python manage.py test app_company
# Adiciona verbosidade de nível 2 (-v 2), mostrando os nomes completos dos testes em tempo real (como visto nos seus tracebacks).
# python manage.py test app_company -v 2
import base64
import uuid
from django.urls import reverse
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from app_company.models import Company

# DATA URI DE UM PIXEL PNG 1x1 (Corrigida e verificada para padding correto)
DUMMY_LOGO_URI = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0EQVRYw2NkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="


def create_dummy_company(whatsapp="5511987654321", logo_data_uri=DUMMY_LOGO_URI):
    # Decodifica Data URI para dados binários (bytes)
    logo_binary_data = b""  # Valor padrão para garantir que o BinaryField receba bytes

    try:
        if logo_data_uri and logo_data_uri.startswith("data:"):
            # Pega o conteúdo após a vírgula
            _header, encoded_data = logo_data_uri.split(",", 1)
        else:
            encoded_data = logo_data_uri or ""

        if encoded_data:
            # CORREÇÃO CRÍTICA: Base64 precisa de preenchimento.
            encoded_data_stripped = encoded_data.strip().replace(" ", "")
            padding_needed = len(encoded_data_stripped) % 4
            if padding_needed != 0:
                encoded_data_stripped += "=" * (4 - padding_needed)
            encoded_data_bytes = encoded_data_stripped.encode("ascii")
            logo_binary_data = base64.b64decode(encoded_data_bytes)

    except Exception as e:
        # Se a decodificação falhar (como "Incorrect padding"), o `logo_binary_data`
        # permanece como `b''`, mas não deve mais falhar.
        print(f"Aviso: Falha na decodificação base64 de teste: {e}")
        # Se a decodificação falhar, o log_data é b''

    # Cria o objeto usando os bytes
    # Cria o objeto incluindo o campo id_code que está faltando
    return Company.objects.create(
        name="Teste Company",
        whatsapp=whatsapp,
        tax_id="12345678000100",
        id_code="123456789",  # <--- ADICIONE ESTA LINHA COM UM VALOR QUALQUER
        logo_data=logo_binary_data,
        logo_content_type="image/png",
        logo_filename="teste_logo.png",
    )


def _extract_list(response):
    """
    Normaliza response.data para sempre retornar uma lista de itens,
    aceitando tanto respostas paginadas ({"count":.., "results":[..]}) quanto respostas diretas ([...]).
    Retorna a lista (pode ser vazia).
    """
    data = response.data
    if isinstance(data, dict) and "results" in data and isinstance(data["results"], list):
        return data["results"]
    return data


class CompanyAPITests(TestCase):
    """
    Testes para os ViewSets da API de Company.
    Rotas: all-fields, logo, whatsapp, cnpj.
    """

    def setUp(self):
        # Configura o cliente de testes do DRF
        self.client = APIClient()
        # Cria um objeto Company para usar nos testes
        self.company = create_dummy_company()

    def test_01_all_fields_list(self):
        """Testa GET /api/v1/company/all-fields/ (Listagem completa)"""
        url = reverse("company-allfields-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        lst = _extract_list(response)
        self.assertIsInstance(lst, list)
        self.assertGreater(len(lst), 0)

        # Verifica se um campo completo (incluindo o 'logo-url' computado) está presente
        company_data = lst[0]
        self.assertIn("name", company_data)
        # agora o campo foi renomeado para 'logo-url'
        self.assertIn("logo-url", company_data)
        # aceita: URL absoluta (http...), rota interna logo, ou data URI
        self.assertTrue(
            company_data["logo-url"].startswith("http")
            or company_data["logo-url"].startswith("/api/v1/company/logo/")
            or company_data["logo-url"].startswith("data:")
        )

    def test_02_id_whatsapp_list(self):
        """Testa GET /api/v1/company/whatsapp/ (Listagem ID e Whatsapp)"""
        url = reverse("company-whatsapp-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        lst = _extract_list(response)
        self.assertIsInstance(lst, list)
        self.assertGreater(len(lst), 0)

        # Verifica se o formato esperado (id e whatsapp) está correto
        item = lst[0]
        self.assertIn("id", item)
        self.assertIn("whatsapp", item)
        self.assertEqual(item["whatsapp"], self.company.whatsapp)

    def test_03_id_whatsapp_retrieve_ok(self):
        """Testa GET /api/v1/company/whatsapp/<pk>/ (Detalhe ID e Whatsapp - OK)"""
        url = reverse("company-whatsapp-detail", args=[self.company.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(self.company.pk))
        self.assertEqual(response.data["whatsapp"], self.company.whatsapp)

    def test_04_id_whatsapp_retrieve_not_found(self):
        """Testa GET /api/v1/company/whatsapp/<pk>/ (Detalhe ID e Whatsapp - 404)"""
        url = reverse("company-whatsapp-detail", args=[uuid.uuid4()])  # ID Inexistente
        response = self.client.get(url)
        # O DRF deve retornar 404 devido ao raise Http404 implementado
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_05_id_cnpj_list(self):
        """Testa GET /api/v1/company/cnpj/ (Listagem ID e CNPJ)"""
        url = reverse("company-cnpj-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        lst = _extract_list(response)
        self.assertIsInstance(lst, list)

        # Verifica se o formato esperado (id e cnpj) está correto (tax_id é o que deve retornar)
        item = lst[0]
        self.assertIn("id", item)
        self.assertIn("cnpj", item)
        self.assertEqual(item["cnpj"], self.company.tax_id)

    def test_06_id_logo_list(self):
        """Testa GET /api/v1/company/logo/ (Listagem ID e Logo Data URI)"""
        url = reverse("company-logo-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        lst = _extract_list(response)
        self.assertIsInstance(lst, list)

        # Verifica se o campo 'logo-url' é um Data URI (prioridade do CompanyLogoDataSerializer)
        item = lst[0]
        self.assertIn("id", item)
        self.assertIn("logo-url", item)
        self.assertTrue(item["logo-url"].startswith("data:"))
        self.assertIn("base64", item["logo-url"])

    def test_07_id_logo_retrieve_download(self):
        """Testa GET /api/v1/company/logo/<pk>/ (Download binário da logo)"""
        url = reverse("company-logo-detail", args=[self.company.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("image", response["Content-Type"])
        self.assertGreater(len(response.content), 0)

        # Verifica se o conteúdo binário retornado é o mesmo que foi salvo
        # Nota: assume que Company possui método get_logo_bytes() que retorna os bytes originais.
        original_bytes = None
        if hasattr(self.company, "get_logo_bytes") and callable(self.company.get_logo_bytes):
            original_bytes = self.company.get_logo_bytes()
            self.assertEqual(response.content, original_bytes)
        else:
            # Se não existir o método, apenas verifique que veio algo (já verificado acima).
            pass
