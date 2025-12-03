# app_metrics/views.py
from django.apps import apps
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi


class ActiveRafflesView(APIView):
    permission_classes = (AllowAny,)

    @swagger_auto_schema(
        operation_id="isActive",
        operation_summary="Número de rifas ativas",
        operation_description="Lista rifas ativas",
        tags=["Métricas"],
        responses={
            200: openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    "active_raffles": openapi.Schema(type=openapi.TYPE_INTEGER)
                },
            )
        },
    )
    def get(self, request):
        """
        Retorna {"active_raffles": <n>} contando rifas ativas em app_raffles.
        Lógica:
         - se existir campo booleano `is_active` ou `active` filtra por True
         - se existir campo `status` filtra por 'active' (case-insensitive)
         - senão, retorna contagem total como fallback
        """
        try:
            Model = apps.get_model("app_raffles", "Raffle")
        except LookupError:
            return Response({"detail": "Modelo app_raffles.Raffle não encontrado."}, status=404)

        field_names = [f.name for f in Model._meta.fields]

        if "is_active" in field_names:
            qs = Model.objects.filter(is_active=True)
        elif "active" in field_names:
            qs = Model.objects.filter(active=True)
        elif "status" in field_names:
            qs = Model.objects.filter(status__iexact="active")
        else:
            qs = Model.objects.all()  # fallback: conta tudo

        count = qs.count()
        return Response({"active_raffles": count})
