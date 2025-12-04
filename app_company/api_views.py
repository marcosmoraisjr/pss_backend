# app_company/api_views.py
from typing import Optional
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .models import Company
from .serializers import CompanySerializer
from app_core.errors.serializer import ErrorResponseSerializer  # padrão do projeto


class CompanyProfileViewSet(viewsets.ViewSet):
    """
    ViewSet read-only para expor dados da Company no mesmo padrão do projeto.
    Rotas (registrado em /api/v1/company/):
      GET /api/v1/company/id-whatsapp/ -> { "id": "<pk>", "whatsapp": "<valor>" }
      GET /api/v1/company/all-fields/  -> CompanySerializer (primeira company)
    """
    permission_classes = [AllowAny]

    # ---------------------------
    # GET /api/v1/company/id-cnpj/
    # ---------------------------
    @swagger_auto_schema(
        tags=["Empresa"],
        operation_id="companyIdCNPJ",
        operation_summary="ID e CNPJ da empresa cadastrada",
        operation_description="Retorna os campos `id` e `cnpj` da primeira empresa cadastrada.",
        responses={
            200: openapi.Response(
                description="Dados retornados com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(type=openapi.TYPE_STRING, description="ID da empresa (UUID ou int)"),
                        "cnpj": openapi.Schema(type=openapi.TYPE_STRING, description="CNPJ (pode ser null)", nullable=True),
                    },
                ),
            ),
            404: ErrorResponseSerializer,
        },
    )
    @action(detail=False, methods=["get"], url_path="id-cnpj")
    def id_cnpj(self, request: Request) -> Response:
        company: Optional[Company] = Company.objects.first()
        if not company:
            return Response({"detail": "Nenhuma empresa cadastrada."}, status=status.HTTP_404_NOT_FOUND)

        # tenta localizar o campo cnpj/tax_id/cpf de forma tolerante
        cnpj_value = None
        for attr in ("tax_id", "cnpj", "cpf"):
            if hasattr(company, attr):
                cnpj_value = getattr(company, attr)
                break

        return Response({"id": str(company.pk), "cnpj": cnpj_value}, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        operation_id="companyIdWhatsapp",
        operation_summary="ID e WhatsApp da empresa cadastrada",
        operation_description="Retorna os campos `id` e `whatsapp` da primeira empresa cadastrada.",
        tags=["Empresa"],
        responses={
            200: openapi.Response(
                description="Dados retornados com sucesso.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(type=openapi.TYPE_STRING, description="ID da empresa (UUID ou int)"),
                        "whatsapp": openapi.Schema(type=openapi.TYPE_STRING, description="WhatsApp / telefone (pode ser null)"),
                    },
                ),
            ),
            404: openapi.Response(description="Nenhuma empresa cadastrada.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="id-whatsapp")
    def id_whatsapp(self, request: Request) -> Response:
        company: Optional[Company] = Company.objects.first()
        if not company:
            return Response({"detail": "Nenhuma empresa cadastrada."}, status=status.HTTP_404_NOT_FOUND)

        # tenta localizar o campo whatsapp de forma tolerante
        whatsapp_value = None
        for attr in ("whatsapp", "phone", "phone_number", "whatsapp_number", "contact_whatsapp"):
            if hasattr(company, attr):
                whatsapp_value = getattr(company, attr)
                break

        return Response({"id": str(company.pk), "whatsapp": whatsapp_value}, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="companyAllFields",
        operation_summary="Dados completos da empresa",
        operation_description="Retorna todos os campos da primeira empresa cadastrada (CompanySerializer).",
        tags=["Empresa"],
        responses={
            200: openapi.Response(
                description="Dados da empresa retornados com sucesso.",
                schema=CompanySerializer,
            ),
            404: openapi.Response(description="Nenhuma empresa cadastrada.", schema=ErrorResponseSerializer),
        },
    )
    @action(detail=False, methods=["get"], url_path="all-fields")
    def all_fields(self, request: Request) -> Response:
        company: Optional[Company] = Company.objects.first()
        if not company:
            return Response({"detail": "Nenhuma empresa cadastrada."}, status=status.HTTP_404_NOT_FOUND)

        serializer = CompanySerializer(company)
        return Response(serializer.data, status=status.HTTP_200_OK)
