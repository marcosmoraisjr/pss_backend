import base64
from typing import Optional

from rest_framework import serializers
from app_company.models import Company


class CompanySerializer(serializers.ModelSerializer):
    """
    Serializer completo da Company. Expondo todos os campos do model
    e adicionando o campo computado `logo_url` (URL absoluta ou data URI).
    Na saída final (to_representation) renomeamos a chave para 'logo-url'
    para que o Swagger/JSON mostre exatamente esse nome.
    """
    # campo interno do serializer; será renomeado para 'logo-url' na saída
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = Company
        # Mantemos "__all__" para incluir todos os campos do model. O campo
        # 'logo_url' é um campo extra declarado acima e será incluído.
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
          2) rota fallback '/api/v1/company/id-logo/<pk>/' (prioriza rota que funciona)
          3) data URI se existir logo_data (apenas como último recurso)
        Observação: ordem preferida aqui usa rota que você já informou que funciona.
        """
        # 1) URL (FileField)
        url = self._get_file_url(obj)
        if url:
            return url

        # 2) fallback: rota que serve o arquivo (id-logo) - preferida quando request disponível
        request = self.context.get("request")
        if request:
            try:
                base = request.build_absolute_uri("/")
                return base.rstrip("/") + f"/api/v1/company/id-logo/{obj.pk}/"
            except Exception:
                return f"/api/v1/company/id-logo/{obj.pk}/"

        # 3) data URI - último recurso
        data_uri = self._logo_data_to_data_uri(obj)
        if data_uri:
            return data_uri

        return None

    # método que o DRF chama para SerializerMethodField
    def get_logo_url(self, obj):
        return self._get_logo(obj)

    def to_representation(self, instance):
        """
        Convert representation to JSON and rename the 'logo_url' key to 'logo-url'
        so it appears with hyphen in Swagger/UI as requested.
        """
        rep = super().to_representation(instance)

        # renomeia logo_url -> logo-url (apenas se existir)
        # também lida com possíveis nomes antigos ('logo') se presentes
        if "logo_url" in rep:
            rep["logo-url"] = rep.pop("logo_url")
        elif "logo" in rep:
            # caso algum outro campo 'logo' tenha sido incluído anteriormente
            rep["logo-url"] = rep.pop("logo")

        return rep


class CompanyLogoDataSerializer(CompanySerializer):
    """
    Serializer simplificado para exibir apenas ID e o logo (como URL ou Data URI)
    na listagem da rota /api/v1/company/logo/ (ou onde for aplicável).
    Herdamos do CompanySerializer para reutilizar os métodos de tratamento da logo.
    """
    class Meta(CompanySerializer.Meta):
        # note: usamos 'logo_url' aqui porque é o nome interno do campo;
        # to_representation irá renomear para 'logo-url' na saída JSON.
        fields = ("id", "logo_url")

    def _get_logo(self, obj):
        """
        Ordem de preferência específica para a rota de listagem de logos:
          1) Data URI (se houver logo_data) - prioritário para esta view
          2) URL absoluta de FileField (se existir)
          3) fallback para '/api/v1/company/id-logo/<pk>/' (último recurso)
        """
        # 1) Data URI (prioridade máxima nesta serializer)
        data_uri = self._logo_data_to_data_uri(obj)
        if data_uri:
            return data_uri

        # 2) URL (FileField)
        url = self._get_file_url(obj)
        if url:
            return url

        # 3) fallback: rota que serve o arquivo (id-logo)
        request = self.context.get("request")
        if request:
            try:
                base = request.build_absolute_uri("/")
                return base.rstrip("/") + f"/api/v1/company/id-logo/{obj.pk}/"
            except Exception:
                return f"/api/v1/company/id-logo/{obj.pk}/"

        return None
