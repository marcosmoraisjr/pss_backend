#app_rafles/views.py
from typing import Optional
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .models import Raffle, RaffleImage, RaffleSeller
from .serializers import (
    RaffleCreateUpdateSerializer,
    RaffleImageCreateSerializer,
    RaffleImageSerializer,
    RaffleSerializer,
    RaffleSellerSerializer,
    RaffleSellerCreateSerializer,
    RaffleResponseSerializer,
    RaffleImageResponseSerializer,
    RaffleSellerResponseSerializer,
)
from .services.raffle_services import (
    list_raffles,
    get_raffle_by_id,
    get_raffle_by_slug,
    create_raffle,
    update_raffle,
    delete_raffle,
)
from .services.raffle_images_services import (
    list_raffle_images,
    add_image_to_raffle,
    get_raffle_image_by_id,
    delete_raffle_image,
    get_image_data,
)
from .services.raffle_sellers_services import (
    list_seller_links,
    create_seller_link,
    delete_seller_link,
)
from app_core.errors.serializer import ErrorResponseSerializer
from app_core.errors import HttpError


def serve_raffle_image(request, raffle_id, image_id):
    """View simples para servir imagens do banco de dados (usado pelo admin)."""
    try:
        raffle_image = RaffleImage.objects.get(pk=image_id, raffle_id=raffle_id)
    except RaffleImage.DoesNotExist:
        return HttpResponse("Imagem não encontrada", status=404)

    if not raffle_image.image_data:
        return HttpResponse("Imagem sem dados", status=404)

    response = HttpResponse(bytes(raffle_image.image_data), content_type=raffle_image.content_type)
    response["Cache-Control"] = "public, max-age=31536000"
    return response


class RaffleViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ["list", "retrieve", "retrieve_by_slug", "list_images", "get_image_file"]:
            return [AllowAny()]
        return [permission() for permission in self.permission_classes]

    @swagger_auto_schema(
        operation_id="listRaffles",
        operation_summary="Listar rifas",
        operation_description=(
            "Retorna uma lista de rifas.\n\n"
            "Você pode filtrar pelo status usando o parâmetro de query `status`.\n"
            "Status válidos: `draft`, `active`, `finished`, `canceled`."
        ),
        tags=["Rifas"],
        manual_parameters=[
            openapi.Parameter(
                name="status",
                in_=openapi.IN_QUERY,
                type=openapi.TYPE_STRING,
                required=False,
                description="Filtra as rifas pelo status.",
                enum=[choice[0] for choice in Raffle.Status.choices],
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de rifas retornada com sucesso.",
                schema=RaffleResponseSerializer(many=True),
            ),
            400: openapi.Response(
                description="Parâmetros inválidos (ex.: status inválido).",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def list(self, request: Request) -> Response:
        status_param: Optional[str] = request.query_params.get("status")
        raffles = list_raffles(status=status_param)
        serializer = RaffleResponseSerializer(raffles, many=True, context={"request": request})
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="getRaffle",
        operation_summary="Obter rifa por ID",
        operation_description="Retorna os dados completos de uma rifa a partir do seu ID.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Rifa encontrada.",
                schema=RaffleResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def retrieve(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        serializer = RaffleResponseSerializer(raffle, context={"request": request})
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="getRaffleBySlug",
        operation_summary="Obter rifa por slug",
        operation_description="Retorna os dados completos de uma rifa a partir do seu slug.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Rifa encontrada.",
                schema=RaffleResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=False, methods=["get"], url_path=r"slug/(?P<slug>[\w-]+)")
    def retrieve_by_slug(self, request: Request, slug: str = "") -> Response:
        raffle = get_raffle_by_slug(slug)
        serializer = RaffleResponseSerializer(raffle, context={"request": request})
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="createRaffle",
        operation_summary="Criar nova rifa",
        operation_description=(
            "Cria uma nova rifa.\n\n"
            "Campos obrigatórios:\n"
            "- `title`\n"
            "- `description`\n"
            "- `ticket_price` (centavos)\n"
            "- `max_tickets`\n"
            "- `max_tickets_per_user`\n"
            "- `status` (`draft`, `active`, `finished`, `canceled`)\n"
        ),
        tags=["Rifas"],
        request_body=RaffleCreateUpdateSerializer,
        responses={
            201: openapi.Response(
                description="Rifa criada com sucesso.",
                schema=RaffleResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação do serializer (campos obrigatórios, tipos, etc.).",
                schema=ErrorResponseSerializer,
            ),
            422: openapi.Response(
                description="Regra de negócio violada (ex.: max_tickets_per_user > max_tickets).",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def create(self, request: Request) -> Response:
        serializer = RaffleCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raffle = create_raffle(**serializer.validated_data)
        out = RaffleResponseSerializer(raffle, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="updateRaffle",
        operation_summary="Atualizar rifa",
        operation_description=(
            "Atualiza parcialmente uma rifa.\n\n"
            "Somente os campos enviados no corpo serão modificados."
        ),
        tags=["Rifas"],
        request_body=RaffleCreateUpdateSerializer,
        responses={
            200: openapi.Response(
                description="Rifa atualizada com sucesso.",
                schema=RaffleResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação do serializer.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
            422: openapi.Response(
                description="Regra de negócio violada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def partial_update(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        serializer = RaffleCreateUpdateSerializer(
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        raffle = update_raffle(raffle, **serializer.validated_data)
        out = RaffleResponseSerializer(raffle, context={"request": request})
        return Response(out.data)

    @swagger_auto_schema(
        operation_id="deleteRaffle",
        operation_summary="Excluir rifa",
        operation_description="Exclui definitivamente uma rifa.",
        tags=["Rifas"],
        responses={
            204: openapi.Response(
                description="Rifa excluída com sucesso (sem corpo).",
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
            500: openapi.Response(
                description="Erro interno ao tentar excluir a rifa.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    def destroy(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        delete_raffle(raffle)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @swagger_auto_schema(
        operation_id="listRaffleImages",
        operation_summary="Listar imagens de uma rifa",
        operation_description="Retorna todas as imagens associadas a uma rifa.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Lista de imagens retornada com sucesso.",
                schema=RaffleImageResponseSerializer(many=True),
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["get"], url_path="images")
    def list_images(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        images = list_raffle_images(raffle=raffle)
        serializer = RaffleImageResponseSerializer(images, many=True, context={"request": request})
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="addRaffleImage",
        operation_summary="Adicionar imagem a uma rifa",
        operation_description=(
            "Adiciona uma nova imagem à rifa.\n\n"
            "Limite de **3 imagens por rifa**.\n"
            "Envie o payload como `multipart/form-data` com o campo `image`."
        ),
        tags=["Rifas"],
        request_body=RaffleImageCreateSerializer,
        responses={
            201: openapi.Response(
                description="Imagem adicionada com sucesso.",
                schema=RaffleImageResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação ou limite de imagens excedido.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @list_images.mapping.post
    def add_image(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        serializer = RaffleImageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raffle_image = add_image_to_raffle(
            raffle=raffle,
            **serializer.validated_data,
        )
        out = RaffleImageResponseSerializer(raffle_image, context={"request": request})
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="deleteRaffleImage",
        operation_summary="Excluir imagem de uma rifa",
        operation_description="Exclui uma imagem específica de uma rifa.",
        tags=["Rifas"],
        responses={
            204: openapi.Response(
                description="Imagem excluída com sucesso.",
            ),
            404: openapi.Response(
                description="Rifa ou imagem não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(
        detail=True,
        methods=["delete"],
        url_path=r"images/(?P<image_id>[0-9a-f-]{36})",
    )
    def delete_image(self, request: Request, pk: Optional[str] = None, image_id: str = "") -> Response:
        raffle = get_raffle_by_id(pk)
        raffle_image = get_raffle_image_by_id(raffle=raffle, image_id=image_id)
        delete_raffle_image(raffle_image)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @swagger_auto_schema(
        operation_id="getRaffleImageFile",
        operation_summary="Obter arquivo de imagem de uma rifa",
        operation_description="Retorna o arquivo binário da imagem.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Arquivo de imagem retornado com sucesso.",
            ),
            404: openapi.Response(
                description="Rifa ou imagem não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(
        detail=True,
        methods=["get"],
        url_path=r"images/(?P<image_id>[0-9a-f-]{36})/file",
    )
    def get_image_file(self, request: Request, pk: Optional[str] = None, image_id: str = "") -> HttpResponse:
        raffle = get_raffle_by_id(pk)
        raffle_image = get_raffle_image_by_id(raffle=raffle, image_id=image_id)
        image_data, content_type = get_image_data(raffle_image)
        response = HttpResponse(image_data, content_type=content_type)
        response["Cache-Control"] = "public, max-age=31536000"
        return response

    @swagger_auto_schema(
        operation_id="listRaffleSellers",
        operation_summary="Listar links de vendedores de uma rifa",
        operation_description="Retorna todos os links de vendedores associados a uma rifa.",
        tags=["Rifas"],
        responses={
            200: openapi.Response(
                description="Lista de links de vendedores retornada com sucesso.",
                schema=RaffleSellerResponseSerializer(many=True),
            ),
            404: openapi.Response(
                description="Rifa não encontrada.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(detail=True, methods=["get"], url_path="sellers")
    def list_sellers(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)
        links = list_seller_links(raffle=raffle)
        serializer = RaffleSellerResponseSerializer(links, many=True)
        return Response(serializer.data)

    @swagger_auto_schema(
        operation_id="addRaffleSeller",
        operation_summary="Criar link de vendedor para uma rifa",
        operation_description=(
            "Cria um novo link de vendedor para a rifa.\n\n"
            "Cada combinação de rifa + usuário só pode ter um link."
        ),
        tags=["Rifas"],
        request_body=RaffleSellerCreateSerializer,
        responses={
            201: openapi.Response(
                description="Link de vendedor criado com sucesso.",
                schema=RaffleSellerResponseSerializer,
            ),
            400: openapi.Response(
                description="Erro de validação ou regra de comissão inválida.",
                schema=ErrorResponseSerializer,
            ),
            404: openapi.Response(
                description="Rifa ou usuário não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @list_sellers.mapping.post
    def add_seller(self, request: Request, pk: Optional[str] = None) -> Response:
        raffle = get_raffle_by_id(pk)

        serializer = RaffleSellerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        link = create_seller_link(
            raffle=raffle,
            user=data["user"],
            commission_percent=data["commission_percent"],
            commission_fixed=data.get("commission_fixed"),
        )

        out = RaffleSellerResponseSerializer(link)
        return Response(out.data, status=status.HTTP_201_CREATED)

    @swagger_auto_schema(
        operation_id="deleteRaffleSeller",
        operation_summary="Excluir link de vendedor de uma rifa",
        operation_description="Exclui um link de vendedor específico associado a uma rifa.",
        tags=["Rifas"],
        responses={
            204: openapi.Response(
                description="Link de vendedor excluído com sucesso.",
            ),
            404: openapi.Response(
                description="Rifa ou link de vendedor não encontrado.",
                schema=ErrorResponseSerializer,
            ),
        },
    )
    @action(
        detail=True,
        methods=["delete"],
        url_path=r"sellers/(?P<seller_id>[0-9a-f-]{36})",
    )
    def delete_seller(
        self,
        request: Request,
        pk: Optional[str] = None,
        seller_id: str = "",
    ) -> Response:
        raffle = get_raffle_by_id(pk)

        try:
            link = RaffleSeller.objects.get(pk=seller_id, raffle=raffle)
        except RaffleSeller.DoesNotExist:
            raise HttpError.not_found(
                message="Link de vendedor da rifa não encontrado",
                code="raffle_seller_link_not_found",
                details={"raffle_id": str(raffle.pk), "seller_id": seller_id},
            )

        delete_seller_link(link)
        return Response(status=status.HTTP_204_NO_CONTENT)
