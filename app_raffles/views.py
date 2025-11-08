# app_raffles/views.py
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction

from .models import Raffle, RaffleNumber
from .serializers import (
    RaffleWriteSerializer,
    RaffleReadSerializer,
    RaffleNumberSerializer,
)

class RaffleViewSet(viewsets.ModelViewSet):
    """
    Gestão de Rifas:
    - Listar/Detalhar
    - Criar/Editar/Excluir
    - Ação extra: gerar números com base na faixa configurada
    """
    queryset = Raffle.objects.all().select_related("created_by")
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return RaffleWriteSerializer
        return RaffleReadSerializer

    @action(detail=True, methods=["post"], url_path="gerar-numeros", url_name="gerar_numeros")
    def generate_numbers(self, request, pk=None):
        """
        Gera todos os bilhetes possíveis para esta rifa (min..max),
        ignorando rifas canceladas.
        """
        raffle = self.get_object()
        if raffle.status == Raffle.Status.CANCELADA:
            return Response({"mensagem": "Rifa cancelada: geração de números ignorada.", "total": 0})
        with transaction.atomic():
            total = raffle.generate_numbers_by_digits()
        return Response({"mensagem": f"{total} bilhetes gerados com sucesso.", "total": total})

class RaffleNumberViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Consulta de Números das Rifas (somente leitura).
    """
    queryset = RaffleNumber.objects.select_related("raffle")
    serializer_class = RaffleNumberSerializer
    permission_classes = [permissions.IsAuthenticated]
