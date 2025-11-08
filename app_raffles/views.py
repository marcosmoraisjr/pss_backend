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
    queryset = Raffle.objects.all().select_related("created_by")
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return RaffleWriteSerializer
        return RaffleReadSerializer

    @action(detail=True, methods=["post"], url_path="generate-numbers")
    def generate_numbers(self, request, pk=None):
        raffle = self.get_object()
        with transaction.atomic():
            total = raffle.generate_numbers_by_digits()
        return Response({"message": f"{total} bilhetes gerados com sucesso."})


class RaffleNumberViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RaffleNumber.objects.select_related("raffle")
    serializer_class = RaffleNumberSerializer
    permission_classes = [permissions.IsAuthenticated]
