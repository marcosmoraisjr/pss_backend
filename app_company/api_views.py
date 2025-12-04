# app_company/api_views.py
import base64
from typing import Optional, Union

from django.http import FileResponse, HttpResponse, Http404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .models import Company
from .serializers import CompanySerializer, CompanyLogoDataSerializer # <-- NOVO: Importe o novo serializer
from app_core.errors.serializer import ErrorResponseSerializer  # padrão do projeto

class CompanyAllFieldsViewSet(viewsets.ViewSet):
    """
    ViewSet read-only para listar todas as empresas com o serializer completo.
    GET /api/v1/company/all-fields/
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="companyAllFieldsList",
        operation_summary="Listar todas as empresas (campos completos)",
        operation_description="Retorna lista de todas as empresas cadastradas, usando o CompanySerializer completo.",
        tags=["Empresa"],
    )
    def list(self, request: Request) -> Response:
        qs = Company.objects.all().order_by("id")
        serializer = CompanySerializer(qs, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class CompanyLogoViewSet(viewsets.ViewSet):
    """
    ViewSet read-only para a logo da Company.
    GET /api/v1/company/logo/ retorna lista de IDs e Data URI.
    GET /api/v1/company/logo/<pk>/ retorna a imagem diretamente.
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="companyLogoList",
        operation_summary="Lista de logos em Data URI",
        operation_description="Retorna lista de objetos com ID e a logo em Data URI (Base64).",
        tags=["Empresa"],
        responses={
            200: openapi.Response(
                description="Dados retornados com sucesso.",
                schema=CompanyLogoDataSerializer(many=True), # <-- MODIFICADO: Usa o novo serializer
            )
        },
    )
    def list(self, request: Request) -> Response:
        qs = Company.objects.all().order_by("id")
        # MODIFICADO: Usa o serializer que retorna ID e Data URI (logo)
        serializer = CompanyLogoDataSerializer(qs, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


    @swagger_auto_schema(
        operation_id="companyLogoRetrieve",
        operation_summary="Download da logo por ID",
        operation_description="Retorna o arquivo binário da logo (útil para tag <img>).",
        tags=["Empresa"],
        responses={
            200: openapi.Response(
                description="Arquivo retornado com sucesso (Content-Type: image/*)."
            ),
            404: ErrorResponseSerializer,
        },
    )
    def retrieve(self, request: Request, pk=None) -> Union[Response, HttpResponse, FileResponse]:
        try:
            c = Company.objects.get(pk=pk)
        except Company.DoesNotExist:
            raise Http404

        raw = getattr(c, "logo_data", None)
        if not raw:
            raise Http404

        if isinstance(raw, memoryview):
            content = raw.tobytes()
        elif isinstance(raw, (bytes, bytearray)):
            content = bytes(raw)
        else:
            # Assumir que raw é um data URI ou base64 string
            if isinstance(raw, str) and raw.startswith("data:"):
                # Simplesmente retira o cabeçalho data:image/png;base64,
                try:
                    _header, encoded_data = raw.split(",", 1)
                    content = base64.b64decode(encoded_data)
                except Exception:
                    # Se falhar ao decodificar, trata como 404
                    raise Http404
            elif isinstance(raw, str):
                # Assumir que é base64 puro
                try:
                    content = base64.b64decode(raw)
                except Exception:
                    raise Http404
            elif hasattr(raw, "read"):
                # Suporte a objetos file-like (se o model tiver FileField/ImageField)
                try:
                    pos = raw.tell()
                    content = raw.read()
                    if pos is not None:
                        raw.seek(pos)
                except Exception:
                    content = None
            else:
                raise Http404

        if not content:
            raise Http404

        content_type = getattr(c, "logo_content_type", "image/png")
        if not content_type:
             content_type = "image/png"


        response = HttpResponse(content, content_type=content_type)
        response['Content-Length'] = len(content)
        # Permite que o browser baixe ou exiba, dependendo do Content-Disposition
        response['Content-Disposition'] = f'inline; filename="{c.pk}_logo.png"' # inline para exibir no <img>
        return response


class CompanyIdWhatsappViewSet(viewsets.ViewSet):
    """
    ViewSet read-only para listar id e whatsapp de todas as empresas.
    GET /api/v1/company/id-whatsapp/
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="companyIdWhatsappList",
        operation_summary="Listar id e whatsapp de todas empresas",
        operation_description="Retorna lista de objetos com id e whatsapp.",
        tags=["Empresa"],
    )
    def list(self, request: Request) -> Response:
        qs = Company.objects.all().order_by("id")
        data = []
        for c in qs:
            val = getattr(c, "whatsapp", None)
            data.append({"id": str(c.pk), "whatsapp": val})
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="companyIdWhatsappRetrieve",
        operation_summary="ID e Whatsapp de uma empresa",
        operation_description="Retorna id e whatsapp da empresa informada.",
        tags=["Empresa"],
    )
    def retrieve(self, request: Request, pk=None) -> Response:
        try:
            c = Company.objects.get(pk=pk)
        except Company.DoesNotExist:
            return Response({"detail": "Empresa não encontrada."}, status=status.HTTP_404_NOT_FOUND)

        val = getattr(c, "whatsapp", None)
        return Response({"id": str(c.pk), "whatsapp": val}, status=status.HTTP_200_OK)


class CompanyIdCNPJViewSet(viewsets.ViewSet):
    """
    ViewSet read-only para listar id e cnpj de todas as empresas.
    GET /api/v1/company/id-cnpj/
    GET /api/v1/company/id-cnpj/<pk>/
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="companyIdCNPJList",
        operation_summary="Listar id e cnpj de todas empresas",
        operation_description="Retorna lista de objetos com id e cnpj.",
        tags=["Empresa"],
    )
    def list(self, request: Request) -> Response:
        qs = Company.objects.all().order_by("id")
        data = []
        for c in qs:
            val = None
            for attr in ("tax_id", "cnpj", "cpf"):
                if hasattr(c, attr):
                    val = getattr(c, attr)
                    break
            data.append({"id": str(c.pk), "cnpj": val})
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="companyIdCNPJRetrieve",
        operation_summary="ID e CNPJ de uma empresa",
        operation_description="Retorna id e cnpj da empresa informada.",
        tags=["Empresa"],
    )
    def retrieve(self, request: Request, pk=None) -> Response:
        try:
            c = Company.objects.get(pk=pk)
        except Company.DoesNotExist:
            return Response({"detail": "Empresa não encontrada." }, status=status.HTTP_404_NOT_FOUND)

        val = None
        for attr in ("tax_id", "cnpj", "cpf"):
            if hasattr(c, attr):
                val = getattr(c, attr)
                break
        return Response({"id": str(c.pk), "cnpj": val}, status=status.HTTP_200_OK)