from rest_framework import serializers
from .models import Raffle, RaffleNumber


# ============
#  RIFAS
# ============

class RaffleWriteSerializer(serializers.ModelSerializer):
    """
    Serializer de escrita/edição de Rifa.
    """

    # Mantemos "digits" opcional aqui para permitir cálculo automático do range.
    digits = serializers.IntegerField(
        write_only=True, required=False, min_value=1, max_value=9,
        label="Quantidade de dígitos",
        help_text="Quantidade de dígitos do bilhete (1 a 9). Define o intervalo de números gerados."
    )

    class Meta:
        model = Raffle
        fields = [
            "id",
            "title",
            "description",
            "category",
            "image_1",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "digits",
            "number_min",
            "number_max",
            "ticket_price_cents",
            "max_tickets_per_user",
            "start_date",
            "end_date",
            "status",
            "winner_number",
            "winner_user",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["number_min", "number_max", "created_by", "created_at", "updated_at"]

        # Rótulos e descrições que aparecem no Swagger/DRF
        extra_kwargs = {
            "title": {"label": "Título", "help_text": "Nome/identificação da rifa."},
            "description": {"label": "Descrição", "help_text": "Descrição resumida do prêmio e regras complementares."},
            "category": {"label": "Categoria", "help_text": "Ex.: Automóveis, Motos, Eletrônicos ou Outros."},
            "image_1": {"label": "Imagem 1"}, "image_2": {"label": "Imagem 2"},
            "image_3": {"label": "Imagem 3"}, "image_4": {"label": "Imagem 4"},
            "image_5": {"label": "Imagem 5"},
            "number_min": {"label": "Número mínimo"},
            "number_max": {"label": "Número máximo"},
            "ticket_price_cents": {
                "label": "Preço do bilhete (centavos)",
                "help_text": "Valor em centavos. Ex.: 1000 = R$ 10,00."
            },
            "max_tickets_per_user": {
                "label": "Máximo de bilhetes por usuário",
                "help_text": "Opcional. Deixe vazio para sem limite."
            },
            "start_date": {
                "label": "Início",
                "help_text": "Data/hora em ISO 8601 (ex.: 2025-11-07T17:48:00Z)."
            },
            "end_date": {
                "label": "Fim",
                "help_text": "Data/hora em ISO 8601 (ex.: 2025-11-07T18:48:00Z)."
            },
            "status": {"label": "Status"},
            "winner_number": {"label": "Número vencedor"},
            "winner_user": {"label": "Vencedor"},
            "created_by": {"label": "Criado por"},
            "created_at": {"label": "Criado em"},
            "updated_at": {"label": "Atualizado em"},
        }

    def validate(self, attrs):
        # Imagens são opcionais — sem validação obrigatória.
        # Preço do bilhete precisa ser positivo
        if attrs.get("ticket_price_cents", 0) <= 0:
            raise serializers.ValidationError({"ticket_price_cents": "Deve ser maior que 0."})

        start, end = attrs.get("start_date"), attrs.get("end_date")
        if start and end and end <= start:
            raise serializers.ValidationError({"end_date": "A data de encerramento deve ser posterior ao início."})

        # Se informar 'digits', calcula o intervalo
        digits = attrs.get("digits")
        if digits:
            attrs["number_min"] = 0
            attrs["number_max"] = (10 ** int(digits)) - 1

        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            validated_data["created_by"] = request.user
        raffle = Raffle(**validated_data)
        raffle.full_clean()
        raffle.save()
        return raffle


class RaffleReadSerializer(serializers.ModelSerializer):
    """
    Serializer de leitura de Rifa com rótulos em PT-BR.
    Mantém datas em ISO (padrão de API).
    """
    digits = serializers.SerializerMethodField(label="Quantidade de dígitos")
    generated_numbers = serializers.SerializerMethodField(label="Bilhetes gerados")
    range_formatted = serializers.SerializerMethodField(label="Intervalo formatado")

    class Meta:
        model = Raffle
        fields = [
            "id",
            "title",
            "description",
            "category",
            "image_1",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "digits",
            "number_min",
            "number_max",
            "range_formatted",
            "ticket_price_cents",
            "max_tickets_per_user",
            "start_date",
            "end_date",
            "status",
            "winner_number",
            "winner_user",
            "created_by",
            "created_at",
            "updated_at",
            "generated_numbers",
        ]
        extra_kwargs = {
            "title": {"label": "Título"},
            "description": {"label": "Descrição"},
            "category": {"label": "Categoria"},
            "image_1": {"label": "Imagem 1"}, "image_2": {"label": "Imagem 2"},
            "image_3": {"label": "Imagem 3"}, "image_4": {"label": "Imagem 4"},
            "image_5": {"label": "Imagem 5"},
            "number_min": {"label": "Número mínimo"},
            "number_max": {"label": "Número máximo"},
            "ticket_price_cents": {"label": "Preço do bilhete (centavos)"},
            "max_tickets_per_user": {"label": "Máximo de bilhetes por usuário"},
            "start_date": {"label": "Início"},
            "end_date": {"label": "Fim"},
            "status": {"label": "Status"},
            "winner_number": {"label": "Número vencedor"},
            "winner_user": {"label": "Vencedor"},
            "created_by": {"label": "Criado por"},
            "created_at": {"label": "Criado em"},
            "updated_at": {"label": "Atualizado em"},
        }

    def get_digits(self, obj):
        return len(str(obj.number_max)) if obj.number_max else None

    def get_generated_numbers(self, obj):
        return obj.numbers.count()

    def get_range_formatted(self, obj):
        try:
            return f"{obj.format_number(obj.number_min)}–{obj.format_number(obj.number_max)}"
        except Exception:
            return f"{obj.number_min}–{obj.number_max}"


# ==================
#  NÚMEROS DE RIFA
# ==================

class RaffleNumberSerializer(serializers.ModelSerializer):
    formatted = serializers.SerializerMethodField(label="Número formatado")

    class Meta:
        model = RaffleNumber
        fields = [
            "id",
            "raffle",
            "number_value",
            "formatted",
            "reserved_until",
            "sold_to_user",
        ]
        extra_kwargs = {
            "raffle": {"label": "Rifa"},
            "number_value": {"label": "Número"},
            "reserved_until": {"label": "Reservado até"},
            "sold_to_user": {"label": "Comprador"},
        }

    def get_formatted(self, obj):
        try:
            return obj.raffle.format_number(obj.number_value)
        except Exception:
            return str(obj.number_value)
