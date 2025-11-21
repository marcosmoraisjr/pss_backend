# app_raffles/views.py
from datetime import datetime

from django.utils import timezone
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from app_core.errors.http_error import httpError
from app_core.errors.serializers import ErrorResponseSerializer

from .models import Raffle
from .serializers import (
    RaffleReadSerializer,
    RaffleWriteSerializer,
    PaginatedRaffleListSerializer,
)


class RaffleListCreateView(APIView):
    """
    GET  -> Listar rifas com paginação.
    POST -> Criar nova rifa (apenas admin/autenticado).
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    @swagger_auto_schema(
        tags=["Rifas"],
        operation_id="ListRaffles",
        operation_summary="Listar rifas",
        operation_description=(
            "Retorna uma lista paginada de rifas ordenadas da mais recente para a mais antiga. "
            "Permite controlar a quantidade de resultados por página usando os parâmetros "
            "`page` (número da página, começando em 1) e `limit` (itens por página).\n\n"
            "Essa rota é pública e pode ser consumida sem autenticação."
        ),
        manual_parameters=[
            openapi.Parameter(
                name="page",
                in_=openapi.IN_QUERY,
                description="Número da página (>= 1). Padrão: 1.",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
            openapi.Parameter(
                name="limit",
                in_=openapi.IN_QUERY,
                description="Quantidade de rifas por página (1 a 50). Padrão: 10.",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        responses={
            200: PaginatedRaffleListSerializer(),
            400: ErrorResponseSerializer(),
            401: ErrorResponseSerializer(),
            429: ErrorResponseSerializer(),
            500: ErrorResponseSerializer(),
        },
        security=[],  
    )
    def get(self, request):
        page = request.query_params.get("page", 1)
        limit = request.query_params.get("limit", 10)

        try:
            limit_int = int(limit)
            if limit_int < 1 or limit_int > 50:
                raise ValueError()
        except ValueError:
            raise httpError.bad_request(
                "Parâmetro 'limit' inválido. Use um número entre 1 e 50.",
                details={"limit": limit},
            )

        paginated = Raffle.objects.list_paginated(page=page, limit=limit_int)
        serializer = RaffleReadSerializer(paginated["raffles"], many=True)

        return Response(
            {
                "pagination": paginated["pagination"],
                "raffles": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(
        tags=["Rifas"],
        operation_id="CreateRaffle",
        operation_summary="Criar rifa",
        operation_description=(
            "Cria uma nova rifa.\n\n"
            "- Requer autenticação via JWT.\n"
            "- Recomenda-se restringir o acesso a usuários administrativos.\n\n"
            "Campos importantes:\n"
            "- `ticket_price`: valor do bilhete em centavos (ex: R$ 9,99 -> 999).\n"
            "- `max_tickets`: quantidade máxima de bilhetes (números gerados de 1 até `max_tickets`).\n"
            "- `max_tickets_per_user`: limite de bilhetes por usuário (NULL = sem limite)."
        ),
        request_body=RaffleWriteSerializer,
        responses={
            201: RaffleReadSerializer(),
            400: ErrorResponseSerializer(),
            401: ErrorResponseSerializer(),
            403: ErrorResponseSerializer(),
            422: ErrorResponseSerializer(),
            429: ErrorResponseSerializer(),
            500: ErrorResponseSerializer(),
        },
    )
    def post(self, request):
        if not request.user.is_authenticated:
            raise httpError.unauthorized("Autenticação obrigatória para criar rifas.")

        if not getattr(request.user, "is_staff", False):
            raise httpError.forbidden("Apenas administradores podem criar rifas.")

        serializer = RaffleWriteSerializer(data=request.data)
        if not serializer.is_valid():
            raise httpError.unprocessable(
                "Dados de rifa inválidos.",
                details=serializer.errors,
            )

        raffle = serializer.save()
        read_serializer = RaffleReadSerializer(raffle)

        return Response(read_serializer.data, status=status.HTTP_201_CREATED)



class RaffleDetailView(APIView):
    """
    GET    -> Obter detalhes de uma rifa por ID.
    PATCH  -> Atualizar uma rifa (admin).
    DELETE -> Remover uma rifa (admin).
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    def _get_raffle_or_404(self, raffle_id):
        raffle = Raffle.objects.get_by_id(raffle_id)
        if raffle is None:
            raise httpError.not_found("Rifa não encontrada.")
        return raffle

    @swagger_auto_schema(
        tags=["Rifas"],
        operation_id="getRaffleById",
        operation_summary="Buscar rifa por ID",
        operation_description=(
            "Retorna todos os dados de uma rifa específica a partir do seu ID (UUID).\n\n"
            "Essa rota é pública e pode ser usada, por exemplo, em páginas de detalhes da rifa."
        ),
        responses={
            200: RaffleReadSerializer(),
            400: ErrorResponseSerializer(),
            404: ErrorResponseSerializer(),
            429: ErrorResponseSerializer(),
            500: ErrorResponseSerializer(),
        },
        security=[], 
    )
    
    def get(self, request, raffle_id):
        raffle = self._get_raffle_or_404(raffle_id)
        serializer = RaffleReadSerializer(raffle)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        tags=["Rifas"],
        operation_id="updateRaffle",
        operation_summary="Atualizar rifa",
        operation_description=(
            "Atualiza parcialmente os dados de uma rifa existente.\n\n"
            "- Requer autenticação via JWT.\n"
            "- Apenas usuários administrativos devem ter permissão.\n"
            "- Somente os campos enviados serão atualizados."
        ),
        request_body=RaffleWriteSerializer,
        responses={
            200: RaffleReadSerializer(),
            400: ErrorResponseSerializer(),
            401: ErrorResponseSerializer(),
            403: ErrorResponseSerializer(),
            404: ErrorResponseSerializer(),
            422: ErrorResponseSerializer(),
            429: ErrorResponseSerializer(),
            500: ErrorResponseSerializer(),
        },
    )
    def patch(self, request, raffle_id):
        if not request.user.is_authenticated:
            raise httpError.unauthorized("Autenticação obrigatória para atualizar rifas.")

        if not getattr(request.user, "is_staff", False):
            raise httpError.forbidden("Apenas administradores podem atualizar rifas.")

        raffle = self._get_raffle_or_404(raffle_id)
        serializer = RaffleWriteSerializer(
            instance=raffle,
            data=request.data,
            partial=True,
        )
        if not serializer.is_valid():
            raise httpError.unprocessable(
                "Dados de rifa inválidos.",
                details=serializer.errors,
            )

        raffle = serializer.save()
        read_serializer = RaffleReadSerializer(raffle)
        return Response(read_serializer.data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        tags=["Rifas"],
        operation_id="deleteRaffle",
        operation_summary="Remover rifa",
        operation_description=(
            "Remove definitivamente uma rifa.\n\n"
            "- Requer autenticação via JWT.\n"
            "- Apenas usuários administrativos devem ter permissão.\n"
            "- Após a remoção, o ID deixa de existir na base."
        ),
        responses={
            204: "Rifa removida com sucesso (sem conteúdo no corpo).",
            400: ErrorResponseSerializer(),
            401: ErrorResponseSerializer(),
            403: ErrorResponseSerializer(),
            404: ErrorResponseSerializer(),
            429: ErrorResponseSerializer(),
            500: ErrorResponseSerializer(),
        },
    )
    def delete(self, request, raffle_id):
        if not request.user.is_authenticated:
            raise httpError.unauthorized("Autenticação obrigatória para remover rifas.")

        if not getattr(request.user, "is_staff", False):
            raise httpError.forbidden("Apenas administradores podem remover rifas.")

        raffle = self._get_raffle_or_404(raffle_id)
        raffle.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RaffleBySlugView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    @swagger_auto_schema(
        tags=["Rifas"],
        operation_id="getRaffleBySlug",
        operation_summary="Buscar rifa por slug",
        operation_description=(
            "Retorna os dados de uma rifa a partir do seu `slug` público.\n\n"
            "Essa rota é ideal para páginas públicas que utilizam o slug na URL, "
            "como `/rifa/{slug}` no frontend."
        ),
        responses={
            200: RaffleReadSerializer(),
            400: ErrorResponseSerializer(),
            404: ErrorResponseSerializer(),
            429: ErrorResponseSerializer(),
            500: ErrorResponseSerializer(),
        },
        security=[],  
    )
    def get(self, request, slug):
        raffle = Raffle.objects.get_by_slug(slug)
        if raffle is None:
            raise httpError.not_found("Rifa não encontrada para o slug informado.")

        serializer = RaffleReadSerializer(raffle)
        return Response(serializer.data, status=status.HTTP_200_OK)
