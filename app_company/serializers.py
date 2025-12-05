# app_company/serializers.py
import base64
from typing import Optional

from rest_framework import serializers
from app_company.models import Company


class CompanySerializer(serializers.ModelSerializer):
    """
    Serializer completo da Company. Expondo todos os campos do model
    e adicionando o campo computado `logo` (URL ou data URI).
    """
    logo = serializers.SerializerMethodField()

    class Meta:
        model = Company
        fields = "__all__"
        read_only_fields = ["id", "created_at"]

    def _get_file_url(self, obj) -> Optional[str]:
        """
        Tenta retornar uma URL absoluta se a Company tiver um FileField (logo, logo_file, image...).
        Usa self.context['request'] quando disponível.
        """
        request = self.context.get("request")
        for attr in ("logo_file", "logo", "image", "logo_image", "file"):
            val = getattr(obj, attr, None)
            if val and hasattr(val, "url"):
                try:
                    return request.build_absolute_uri(val.url) if request else val.url
                except Exception:
                    return val.url
        return None

    def _logo_data_to_data_uri(self, obj) -> Optional[str]:
        """
        Converte o conteúdo guardado no campo `logo_data` (que pode ser: data URI,
        base64 texto, bytes/memoryview, file-like) para um data URI: data:<type>;base64,<b64>
        """
        raw = getattr(obj, "logo_data", None)
        if not raw:
            return None

        # já é data URI
        if isinstance(raw, str) and raw.startswith("data:"):
            return raw

        content_type = getattr(obj, "logo_content_type", "application/octet-stream")

        # string base64 pura
        if isinstance(raw, str):
            return f"data:{content_type};base64,{raw.strip()}"

        # memoryview / bytes / bytearray / file-like
        try:
            if isinstance(raw, memoryview):
                b = raw.tobytes()
            elif isinstance(raw, (bytes, bytearray)):
                b = bytes(raw)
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
                b = data if isinstance(data, (bytes, bytearray)) else data.encode("utf-8")
            else:
                return None

            b64 = base64.b64encode(b).decode("ascii")
            return f"data:{content_type};base64,{b64}"
        except Exception:
            return None

    def _get_logo(self, obj):
        """
        Retorna (preferência para rotas normais como 'all-fields'):
          1) URL absoluta se existir FileField
          2) rota fallback '/api/v1/company/logo/<pk>/' (prioriza a URL de download)
          3) data URI se existir logo_data (apenas como último recurso)
        """
        # 1) URL
        url = self._get_file_url(obj)
        if url:
            return url

        # 2) fallback: rota para baixar o arquivo (serve em <img>) - Prioridade 2
        request = self.context.get("request")
        if request:
            try:
                base = request.build_absolute_uri("/")
                # rota de download por id
                return base.rstrip("/") + f"/api/v1/company/logo/{obj.pk}/"
            except Exception:
                return f"/api/v1/company/logo/{obj.pk}/"

        # 3) data URI - Prioridade 3
        data_uri = self._logo_data_to_data_uri(obj)
        if data_uri:
            return data_uri

        return None

    # método que o DRF chama para SerializerMethodField
    def get_logo(self, obj):
        return self._get_logo(obj)


class CompanyLogoDataSerializer(CompanySerializer):
    """
    Serializer simplificado para exibir apenas ID e o logo (como Data URI)
    na listagem da rota /api/v1/company/logo/.
    Herdamos do CompanySerializer para reutilizar os métodos de tratamento da logo.
    """
    class Meta(CompanySerializer.Meta):
        fields = ("id", "logo")

    # Sobrescrevemos o método para garantir que o logo_data (Data URI) seja priorizado
    # sobre a rota fallback para esta view específica de listagem de logos.
    def _get_logo(self, obj):
        """
        Retorna (preferência para esta rota de LISTAGEM):
          1) URL absoluta se existir FileField
          2) data URI se existir logo_data (Priorizado para esta rota)
          3) rota fallback '/api/v1/company/logo/<pk>/' (último recurso)
        """
        # 1) URL
        url = self._get_file_url(obj)
        if url:
            return url

        # 2) data URI (Prioridade alta neste Serializer)
        data_uri = self._logo_data_to_data_uri(obj)
        if data_uri:
            return data_uri

        # 3) fallback: rota para baixar o arquivo (último recurso)
        request = self.context.get("request")
        if request:
            try:
                base = request.build_absolute_uri("/")
                return base.rstrip("/") + f"/api/v1/company/logo/{obj.pk}/"
            except Exception:
                return f"/api/v1/company/logo/{obj.pk}/"

        return None