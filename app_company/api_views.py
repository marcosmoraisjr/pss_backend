import base64
from typing import Optional, Union

from django.http import Http404, HttpResponse
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .models import Company
from .serializers import CompanySerializer, CompanyLogoDataSerializer
from app_core.errors.serializer import ErrorResponseSerializer

from .api_utils import (
    get_company_or_404,
    logo_raw_to_bytes,
    content_type_or_default,
)

# ------------------------------------------------------------
# /all-fields  → Lista completa da empresa (apenas LIST no schema)
# ------------------------------------------------------------
@swagger_auto_schema(tags=["Empresa"])
class CompanyAllFieldsViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Company.objects.all().order_by("id")
    serializer_class = CompanySerializer
    pagination_class = None   # <<< desabilita paginação

    @swagger_auto_schema(
        operation_id="companyAllFieldsList",
        operation_summary="Listar todas as empresas (campos completos)",
        operation_description="Retorna lista completa de empresas.",
        tags=["Empresa"],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(auto_schema=None)
    def retrieve(self, request, *args, **kwargs):
        return Response(status=405)

# ------------------------------------------------------------
# /id-all-fields/{id}/  → Todos os campos de uma empresa específica
# ------------------------------------------------------------
@swagger_auto_schema(tags=["Empresa"])
class CompanyIdAllFieldsViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Company.objects.all().order_by("id")
    serializer_class = CompanySerializer
    pagination_class = None  # sem paginação

    # OCULTA a rota GET /company/id-all-fields/ (list) do Swagger
    @swagger_auto_schema(auto_schema=None)
    def list(self, request, *args, **kwargs):
        return Response(status=405)

    @swagger_auto_schema(
        operation_id="companyIdAllFieldsRetrieve",
        operation_summary="Obter todos os campos da empresa (por ID)",
        operation_description="Retorna todos os campos de uma única empresa com base no ID fornecido.",
        tags=["Empresa"],
        responses={200: CompanySerializer, 404: ErrorResponseSerializer},
    )
    def retrieve(self, request, pk=None, *args, **kwargs):
        company = get_company_or_404(pk)
        serializer = self.get_serializer(company)
        return Response(serializer.data, status=200)

# ------------------------------------------------------------
# /id-logo  → Logo (lista e retrieve binário)
# ------------------------------------------------------------
@swagger_auto_schema(tags=["Empresa"])
class CompanyLogoViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Company.objects.all().order_by("id")
    serializer_class = CompanyLogoDataSerializer
    pagination_class = None   # <<< desabilita paginação

    @swagger_auto_schema(
        operation_id="companyLogoList",
        operation_summary="Lista de logos",
        operation_description="Retorna lista com ID e logo (Data URI ou URL).",
        tags=["Empresa"],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_id="companyLogoRetrieve",
        operation_summary="Visualização da logo",
        operation_description="Retorna o arquivo binário da logo.",
        tags=["Empresa"],
        responses={
            200: openapi.Response(description="Logo retornada com sucesso."),
            404: ErrorResponseSerializer,
        },
    )
    def retrieve(self, request, pk=None, *args, **kwargs):
        company = get_company_or_404(pk)

        raw = getattr(company, "logo_data", None)
        content = logo_raw_to_bytes(raw)

        if not content:
            raise Http404

        content_type = content_type_or_default(company)

        resp = HttpResponse(content, content_type=content_type)
        resp["Content-Length"] = len(content)
        resp["Content-Disposition"] = f'inline; filename=\"{company.pk}_logo.png\"'
        return resp

# ------------------------------------------------------------
# /id-whatsapp  → Whatsapp
# ------------------------------------------------------------
@swagger_auto_schema(tags=["Empresa"])
class CompanyIdWhatsappViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Company.objects.all().order_by("id")
    # **Adicionado** para evitar erro durante schema generation
    serializer_class = CompanySerializer
    pagination_class = None   # <<< desabilita paginação

    @swagger_auto_schema(
        operation_id="companyIdWhatsappList",
        tags=["Empresa"],
        operation_summary="Listar id + whatsapp",
    )
    def list(self, request):
        data = [
            {"id": str(c.pk), "whatsapp": getattr(c, "whatsapp", None)}
            for c in self.get_queryset()
        ]
        return Response(data, status=200)

    @swagger_auto_schema(
        operation_id="companyIdWhatsappRetrieve",
        tags=["Empresa"],
        operation_summary="Obter id + whatsapp",
    )
    def retrieve(self, request, pk=None):
        company = get_company_or_404(pk)
        return Response(
            {"id": str(company.pk), "whatsapp": getattr(company, "whatsapp", None)},
            status=200,
        )


# ------------------------------------------------------------
# /id-cnpj  → ID + CNPJ/CPF/TAX_ID
# ------------------------------------------------------------
@swagger_auto_schema(tags=["Empresa"])
class CompanyIdCNPJViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Company.objects.all().order_by("id")
    # **Adicionado** para evitar erro durante schema generation
    serializer_class = CompanySerializer
    pagination_class = None  # <<< desabilita paginação

    def _extract_document(self, c: Company):
        for attr in ("tax_id", "cnpj", "cpf"):
            if hasattr(c, attr):
                return getattr(c, attr)
        return None

    @swagger_auto_schema(
        operation_id="companyIdCNPJList",
        tags=["Empresa"],
        operation_summary="Listar id + CNPJ",
    )
    def list(self, request):
        data = [
            {"id": str(c.pk), "cnpj": self._extract_document(c)}
            for c in self.get_queryset()
        ]
        return Response(data, status=200)

    @swagger_auto_schema(
        operation_id="companyIdCNPJRetrieve",
        tags=["Empresa"],
        operation_summary="Obter id + CNPJ",
    )
    def retrieve(self, request, pk=None):
        c = get_company_or_404(pk)
        return Response(
            {"id": str(c.pk), "cnpj": self._extract_document(c)},
            status=200,
        )
