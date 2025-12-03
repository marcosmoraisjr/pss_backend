# app_company/api_views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from django.utils.module_loading import import_string

# Importa Company e CompanySerializer já existentes no app
from .models import Company
from .serializers import CompanySerializer

# Tentativa de suportar drf_yasg se estiver instalado no projeto.
# Se não estiver, definimos um decorator no-op para não quebrar a aplicação.
try:
    from drf_yasg.utils import swagger_auto_schema
    from drf_yasg import openapi
except Exception:
    # no-op decorator que aceita os mesmos parâmetros e retorna a função sem alterações
    def swagger_auto_schema(*a, **kw):
        def _decorator(fn):
            return fn
        return _decorator
    openapi = None  # não será usado quando drf_yasg não estiver disponível


class CompanyMetricsViewSet(viewsets.ViewSet):
    """
    ViewSet read-only para expor métricas/dados da Company no padrão do app_metrics.

    Rotas (quando registrado com prefixo 'company'):
      GET /api/v1/company/id-whatsapp/   -> { "id": "<pk>", "whatsapp": "<valor>" }
      GET /api/v1/company/all-fields/    -> serializer completo da Company (todos os campos)
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="Company_Id_Whatsapp",
        operation_summary="ID e WhatsApp da empresa cadastrada",
        operation_description="Retorna os campos `id` e `whatsapp` da primeira empresa cadastrada.",
        tags=["Empresa"],
    )
    @action(detail=False, methods=["get"], url_path="id-whatsapp")
    def id_whatsapp(self, request):
        company = Company.objects.first()
        if not company:
            return Response({"detail": "Nenhuma empresa cadastrada."}, status=status.HTTP_404_NOT_FOUND)

        # tenta localizar o campo whatsapp, independente do nome exato
        whatsapp_value = None
        for attr in ("whatsapp", "phone", "phone_number", "whatsapp_number", "contact_whatsapp"):
            if hasattr(company, attr):
                whatsapp_value = getattr(company, attr)
                break

        # Retorna id como string (compatível com UUID ou int)
        return Response({"id": str(company.pk), "whatsapp": whatsapp_value}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="Company_All_Fields",
        operation_summary="Dados completos da empresa",
        operation_description="Retorna todos os campos da primeira empresa cadastrada (CompanySerializer).",
        tags=["Empresa"],
    )
    @action(detail=False, methods=["get"], url_path="all-fields")
    def all_fields(self, request):
        company = Company.objects.first()
        if not company:
            return Response({"detail": "Nenhuma empresa cadastrada."}, status=status.HTTP_404_NOT_FOUND)

        serializer = CompanySerializer(company)
        return Response(serializer.data, status=status.HTTP_200_OK)
