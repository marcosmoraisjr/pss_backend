# Helpers e conversões em api_utils.py
# Views apenas orquestram: chamam helpers + serializers + retornam Response.
# Criei para isolar e evitar duplicação na lógica de trabalho com imagem. 
# É um teste para ver se fica bom.
# - get_company_or_404 
# - logo_raw_to_bytes
# -content_type_or_default

# app_company/api_utils.py
import base64
from typing import Optional
from django.http import Http404

from app_company.models import Company


def get_company_or_404(pk):
    try:
        return Company.objects.get(pk=pk)
    except Company.DoesNotExist:
        raise Http404


def logo_raw_to_bytes(raw) -> Optional[bytes]:
    """
    Converte o conteúdo do campo logo_data em bytes, aceitando:
    - memoryview
    - bytes / bytearray
    - base64 string pura
    - data URI
    - file-like objects
    """
    if not raw:
        return None

    if isinstance(raw, memoryview):
        return raw.tobytes()

    if isinstance(raw, (bytes, bytearray)):
        return bytes(raw)

    if isinstance(raw, str) and raw.startswith("data:"):
        try:
            _, encoded = raw.split(",", 1)
            return base64.b64decode(encoded)
        except Exception:
            return None

    if isinstance(raw, str):
        try:
            return base64.b64decode(raw)
        except Exception:
            return None

    if hasattr(raw, "read"):
        try:
            pos = None
            try:
                pos = raw.tell()
            except Exception:
                pos = None

            data = raw.read()

            if pos is not None:
                try:
                    raw.seek(pos)
                except Exception:
                    pass

            if isinstance(data, (bytes, bytearray)):
                return bytes(data)
            return str(data).encode("utf-8")
        except Exception:
            return None

    return None


def content_type_or_default(obj, default="image/png") -> str:
    ctype = getattr(obj, "logo_content_type", None)
    return ctype or default
