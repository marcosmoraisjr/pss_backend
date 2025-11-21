from typing import TypedDict
from rest_framework import serializers


class PaginationInfo(TypedDict):
    page: int
    limit: int
    total: int
    totalPages: int
    hasNext: bool
    hasPrev: bool


class PaginatedResponse(TypedDict, total=False):
    """
    Estrutura base:
    {
        "pagination": { ... },
        "<nome>": [...]
    }
    """
    pagination: PaginationInfo


class PaginationSerializer(serializers.Serializer):
    page = serializers.IntegerField(help_text="Página atual (começando em 1).")
    limit = serializers.IntegerField(help_text="Quantidade de itens por página.")
    total = serializers.IntegerField(help_text="Total de registros encontrados.")
    totalPages = serializers.IntegerField(help_text="Total de páginas disponíveis.")
    hasNext = serializers.BooleanField(help_text="Se há próxima página.")
    hasPrev = serializers.BooleanField(help_text="Se há página anterior.")