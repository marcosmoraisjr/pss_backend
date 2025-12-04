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

from ..models import Company
from ..serializers import CompanySerializer
from app_core.errors.serializer import ErrorResponseSerializer  # padrão do projeto

class CompanyProfileViewSet(viewsets.ViewSet):
    """
    ViewSet read-only com rotas utilitárias da Company que já existiam.
    Mantive os métodos originais (all_fields, id-cnpj, id-whatsapp) para compatibilidade.
    """
    permission_classes = [AllowAny]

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

        serializer = CompanySerializer(company, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


# ---------------------------
# NOVOS ViewSets para rotas pedidas
# ---------------------------

class CompanyAllFieldsViewSet(viewsets.ViewSet):
    """
    GET  /api/v1/company/all-fields/       -> lista com todos os companies (CompanySerializer)
    GET  /api/v1/company/all-fields/<pk>/  -> CompanySerializer de uma company específica
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="companyAllFieldsList",
        operation_summary="Listar dados de todas as empresas",
        operation_description="Retorna lista com todos os campos das empresas.",
        responses={200: CompanySerializer(many=True)},
        tags=["Empresa"],
    )
    def list(self, request: Request) -> Response:
        qs = Company.objects.all().order_by("id")
        serializer = CompanySerializer(qs, many=True, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="companyAllFieldsRetrieve",
        operation_summary="Dados completos de uma empresa",
        operation_description="Retorna os campos completos de uma empresa específica.",
        responses={200: CompanySerializer, 404: ErrorResponseSerializer},
        tags=["Empresa"],
    )
    def retrieve(self, request: Request, pk=None) -> Response:
        try:
            company = Company.objects.get(pk=pk)
        except Company.DoesNotExist:
            return Response({"detail": "Empresa não encontrada."}, status=status.HTTP_404_NOT_FOUND)

        serializer = CompanySerializer(company, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class CompanyLogoViewSet(viewsets.ViewSet):
    """
    Rotas para logos:
      GET /api/v1/company/logo/        -> lista (JSON) com logo (campo `logo`) de todas empresas
      GET /api/v1/company/logo/<pk>/   -> retorna O ARQUIVO BINÁRIO da empresa <pk> (Content-Type correto)
    """
    permission_classes = [AllowAny]

    @swagger_auto_schema(
        operation_id="companyLogoList",
        operation_summary="Listar logos (JSON)",
        operation_description="Retorna lista com campo `logo` (URL ou data URI) para todas as empresas.",
        responses={200: CompanySerializer(many=True)},
        tags=["Empresa"],
    )
    def list(self, request: Request) -> Response:
        qs = Company.objects.all().order_by("id")
        serializer = CompanySerializer(qs, many=True, context={"request": request})
        # devolvemos o serializer completo; frontend pode usar field `logo`
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="companyLogoRetrieve",
        operation_summary="Arquivo binário do logo de uma empresa",
        operation_description="Retorna o binário da imagem (Content-Type correto) para a empresa indicada pelo pk.",
        responses={
            200: openapi.Response(description="Imagem retornada (binary)"),
            404: openapi.Response(description="Nenhuma imagem disponível.", schema=ErrorResponseSerializer),
        },
        tags=["Empresa"],
    )
    def retrieve(self, request: Request, pk=None) -> Union[HttpResponse, Response]:
        try:
            company = Company.objects.get(pk=pk)
        except Company.DoesNotExist:
            return Response({"detail": "Empresa não encontrada."}, status=status.HTTP_404_NOT_FOUND)

        # 1) tenta servir FileField comum (preferível)
        for attr in ("logo_file", "logo", "image", "logo_image", "file"):
            file_obj = getattr(company, attr, None)
            if not file_obj:
                continue
            try:
                if hasattr(file_obj, "path"):
                    return FileResponse(open(file_obj.path, "rb"), content_type=getattr(company, "logo_content_type", "application/octet-stream"))

                if hasattr(file_obj, "read"):
                    pos = None
                    try:
                        pos = file_obj.tell()
                    except Exception:
                        pos = None
                    data = file_obj.read()
                    try:
                        if pos is not None:
                            file_obj.seek(pos)
                    except Exception:
                        pass
                    if isinstance(data, str):
                        data = data.encode("utf-8")
                    return HttpResponse(data, content_type=getattr(company, "logo_content_type", "application/octet-stream"))

                if hasattr(file_obj, "url"):
                    # redireciona para URL do storage externo
                    return HttpResponse(status=status.HTTP_302_FOUND, headers={"Location": file_obj.url})
            except FileNotFoundError:
                continue
            except Exception:
                continue

        # 2) fallback: logo_data armazenado no DB
        raw = getattr(company, "logo_data", None)
        if not raw:
            return Response({"detail": "Nenhuma imagem disponível."}, status=status.HTTP_404_NOT_FOUND)

        # data URI "data:<type>;base64,<b64>"
        if isinstance(raw, str) and raw.startswith("data:"):
            try:
                header, b64 = raw.split(",", 1)
                ct = header.split(";")[0].replace("data:", "") or getattr(company, "logo_content_type", "application/octet-stream")
                b64_clean = "".join(b64.split())
                binary = base64.b64decode(b64_clean)
                return HttpResponse(binary, content_type=ct)
            except Exception:
                return Response({"detail": "Formato de data URI inválido."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # string base64 pura
        if isinstance(raw, str):
            try:
                b64_clean = "".join(raw.split())
                binary = base64.b64decode(b64_clean)
                ct = getattr(company, "logo_content_type", "application/octet-stream")
                return HttpResponse(binary, content_type=ct)
            except Exception:
                try:
                    return HttpResponse(raw.encode("utf-8"), content_type=getattr(company, "logo_content_type", "application/octet-stream"))
                except Exception:
                    return Response({"detail": "logo_data inválido."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # memoryview / bytes / bytearray / file-like
        try:
            if isinstance(raw, memoryview):
                binary = raw.tobytes()
            elif isinstance(raw, (bytes, bytearray)):
                binary = bytes(raw)
            elif hasattr(raw, "read"):
                pos = None
                try:
                    pos = raw.tell()
                except Exception:
                    pos = None
                data = raw.read()
                try:
                    if pos is not None:
                        raw.seek(pos)
                except Exception:
                    pass
                binary = data if isinstance(data, (bytes, bytearray)) else data.encode("utf-8")
            else:
                return Response({"detail": "Formato de logo_data não suportado."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            ct = getattr(company, "logo_content_type", "application/octet-stream")
            return HttpResponse(binary, content_type=ct)
        except Exception:
            return Response({"detail": "Erro ao processar a imagem."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CompanyIdWhatsappViewSet(viewsets.ViewSet):
    """
    GET /api/v1/company/id-whatsapp/       -> lista de {id, whatsapp}
    GET /api/v1/company/id-whatsapp/<pk>/  -> {id, whatsapp} da company <pk>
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
            # busca campo whatsapp de forma tolerante
            val = None
            for attr in ("whatsapp", "phone", "phone_number", "whatsapp_number", "contact_whatsapp"):
                if hasattr(c, attr):
                    val = getattr(c, attr)
                    break
            data.append({"id": str(c.pk), "whatsapp": val})
        return Response(data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_id="companyIdWhatsappRetrieve",
        operation_summary="ID e whatsapp de uma empresa",
        operation_description="Retorna id e whatsapp da empresa informada.",
        tags=["Empresa"],
    )
    def retrieve(self, request: Request, pk=None) -> Response:
        try:
            c = Company.objects.get(pk=pk)
        except Company.DoesNotExist:
            return Response({"detail": "Empresa não encontrada."}, status=status.HTTP_404_NOT_FOUND)

        val = None
        for attr in ("whatsapp", "phone", "phone_number", "whatsapp_number", "contact_whatsapp"):
            if hasattr(c, attr):
                val = getattr(c, attr)
                break
        return Response({"id": str(c.pk), "whatsapp": val}, status=status.HTTP_200_OK)


class CompanyIdCNPJViewSet(viewsets.ViewSet):
    """
    GET /api/v1/company/id-cnpj/       -> lista de {id, cnpj}
    GET /api/v1/company/id-cnpj/<pk>/  -> {id, cnpj} da company <pk>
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
            return Response({"detail": "Empresa não encontrada."}, status=status.HTTP_404_NOT_FOUND)

        val = None
        for attr in ("tax_id", "cnpj", "cpf"):
            if hasattr(c, attr):
                val = getattr(c, attr)
                break
        return Response({"id": str(c.pk), "cnpj": val}, status=status.HTTP_200_OK)