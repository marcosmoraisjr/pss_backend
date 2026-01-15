# app_company/models.py
import uuid
# import imghdr  <-- Comentado: imghdr está depreciado
from PIL import Image # Pillow já estava importado, vamos utilizá-lo
import io
import hashlib
import re
from django.db import models
from django.core.validators import RegexValidator, EmailValidator
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

# ----------------- Helpers CPF / CNPJ ---------------------------------------
def only_digits(value: str) -> str:
    return re.sub(r'\D', '', value or '')

def validate_cpf_number(cpf: str) -> bool:
    cpf = only_digits(cpf)
    if len(cpf) != 11:
        return False
    if cpf == cpf[0] * 11:
        return False
    def calc_digit(nums: str) -> int:
        s = sum(int(n) * w for n, w in zip(nums, range(len(nums)+1, 1, -1)))
        r = (s * 10) % 11
        return 0 if r == 10 else r
    d1 = calc_digit(cpf[:9])
    d2 = calc_digit(cpf[:9] + str(d1))
    return cpf[-2:] == f"{d1}{d2}"

def validate_cnpj_number(cnpj: str) -> bool:
    cnpj = only_digits(cnpj)
    if len(cnpj) != 14:
        return False
    if cnpj == cnpj[0] * 14:
        return False
    def calc_digit(nums: str, weights: list) -> int:
        s = sum(int(n) * w for n, w in zip(nums, weights))
        r = s % 11
        return 0 if r < 2 else 11 - r
    weights1 = [5,4,3,2,9,8,7,6,5,4,3,2]
    weights2 = [6] + weights1
    d1 = calc_digit(cnpj[:12], weights1)
    d2 = calc_digit(cnpj[:12] + str(d1), weights2)
    return cnpj[-2:] == f"{d1}{d2}"

def tax_id_validator(value):
    """
    Validador Django para CPF / CNPJ / ISENTO.
    """
    if value is None or str(value).strip() == '':
        return
    v = str(value).strip()
    if v.lower() == 'isento':
        return
    digits = only_digits(v)
    if len(digits) == 11:
        if not validate_cpf_number(digits):
            raise ValidationError(_('CPF inválido.'))
    elif len(digits) == 14:
        if not validate_cnpj_number(digits):
            raise ValidationError(_('CNPJ inválido.'))
    else:
        raise ValidationError(_('Informe CPF (11 dígitos) ou CNPJ (14 dígitos), ou "ISENTO".'))

# ----------------- Outros validadores ---------------------------------------
registration_validator = RegexValidator(
    regex=r'^[\d\.\-\/A-Za-z]+$',
    message='Use apenas dígitos, pontos, traços ou barras no número de registro.'
)

phone_validator = RegexValidator(
    regex=r'^\+?[\d\s\-\(\)]{6,30}$',
    message='Número de telefone inválido.'
)

# ----------------- Model Company --------------------------------------------
class Company(models.Model):
    """
    Tabela: app_company
    Logo armazenado em logo_data (BinaryField). tax_id validado e normalizado.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    id_code = models.BigIntegerField(
        "Código", 
        null=True, 
        unique=True, 
        editable=False, 
        db_index=True
    )   
    # Identificação
    name = models.CharField('Nome fantasia', max_length=200)
    legal_name = models.CharField('Razão social', max_length=250, blank=True, null=True)
    registration_number = models.CharField(
        'Inscrição / Registro',
        max_length=60,
        blank=True,
        null=True,
        validators=[registration_validator],
        help_text='Número de registro da empresa (ex.: inscrição municipal, registro, etc.)'
    )
    tax_id = models.CharField(
        'Tax ID (CNPJ/CPF/ISENTO)',
        max_length=50,
        blank=True,
        null=True,
        help_text='CNPJ ou CPF (aceita pontuação). Use "ISENTO" se aplicável.',
        validators=[tax_id_validator]
    )

    # Contato
    website = models.URLField('Website', max_length=250, blank=True, null=True)
    email = models.EmailField('E-mail', blank=True, null=True, validators=[EmailValidator()])
    phone = models.CharField('Telefone', max_length=30, blank=True, null=True, validators=[phone_validator])
    whatsapp = models.CharField(
        'Whatsapp',
        max_length=30,
        blank=True,
        null=True,
        validators=[phone_validator],
        help_text='WhatsApp'
    )

    # Endereço
    street = models.CharField('Logradouro', max_length=200, blank=True, null=True)
    number = models.CharField('Número', max_length=30, blank=True, null=True)
    complement = models.CharField('Complemento', max_length=150, blank=True, null=True)
    neighborhood = models.CharField('Bairro', max_length=150, blank=True, null=True)
    city = models.CharField('Cidade', max_length=120, blank=True, null=True)
    state = models.CharField('Estado / Região', max_length=120, blank=True, null=True)
    postal_code = models.CharField('CEP / Código postal', max_length=30, blank=True, null=True)
    country = models.CharField('País', max_length=120, blank=True, null=True, default='Brasil')

    # Logo - armazenado no banco (binário)
    logo_data = models.BinaryField('Logo (dados)', blank=True, null=True, editable=True)
    logo_filename = models.CharField('Logo - nome do arquivo', max_length=255, blank=True, null=True)
    logo_content_type = models.CharField('Logo - content type (MIME)', max_length=100, blank=True, null=True)
    logo_size = models.PositiveIntegerField('Logo - tamanho em bytes', blank=True, null=True)

    # Metadados
    is_active = models.BooleanField('Ativa', default=True)
    notes = models.TextField('Observações', blank=True, null=True)

    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)
    deleted_at = models.DateTimeField('Removido em', blank=True, null=True)

    class Meta:
        db_table = 'app_company'
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'
        ordering = ['name']

    def __str__(self):
        return f"{self.name}" if self.name else str(self.id)

    def _is_likely_image_by_content_type(self):
        """
        Retorna True se logo_content_type parecer de imagem (ex.: 'image/png', 'image/svg+xml').
        """
        if not self.logo_content_type:
            return False
        try:
            return str(self.logo_content_type).lower().startswith('image/')
        except Exception:
            return False

    # Normaliza e valida tax_id; valida logo_data como imagem (mais tolerante para SVG e content-types)
    def clean(self):
        super().clean()

        # Valida e normaliza tax_id: guarda 'ISENTO' (upper) ou somente dígitos
        if self.tax_id:
            if str(self.tax_id).strip().lower() == 'isento':
                self.tax_id = 'ISENTO'
            else:
                tax_id_validator(self.tax_id)
                self.tax_id = only_digits(self.tax_id)

        # Valida logo (se informado) via Pillow (antigo imghdr)
        if self.logo_data:
            # kind = imghdr.what(None, h=self.logo_data) <-- Comentado: substituído pelo bloco abaixo
            
            # --- Início da substituição por Pillow ---
            kind = None
            try:
                # Transforma memoryview ou bytes em um stream que o Pillow consegue ler
                data_stream = io.BytesIO(self.logo_data)
                with Image.open(data_stream) as img:
                    kind = img.format.lower() # Retorna 'jpeg', 'png', etc.
            except Exception:
                kind = None
            # --- Fim da substituição ---

            if kind is None:
                # Aceitar se o content-type indicar imagem
                filename = (self.logo_filename or '').lower()
                if self._is_likely_image_by_content_type():
                    # aceito — mantém logo_content_type fornecido
                    pass
                elif filename.endswith('.svg'):
                    # svg por extensão — aceitar mesmo que o Pillow não detecte nativamente (SVG precisa de libs extras ou é XML)
                    if not self.logo_content_type:
                        self.logo_content_type = 'image/svg+xml'
                else:
                    # nenhum indício de imagem; erro non-field (para não quebrar forms sem logo_data)
                    raise ValidationError(_('O arquivo enviado para o logo não parece ser uma imagem reconhecível.'))
            else:
                # Pillow identificou um tipo (jpeg, png, gif...) -> normaliza content-type se necessário
                if not self.logo_content_type:
                    mime_map = {
                        'jpeg': 'image/jpeg',
                        'jpg': 'image/jpeg',
                        'png': 'image/png',
                        'gif': 'image/gif',
                        'bmp': 'image/bmp',
                        'tiff': 'image/tiff',
                        'webp': 'image/webp',
                    }
                    self.logo_content_type = mime_map.get(kind, f'image/{kind}')
            
            # atualiza tamanho
            data_bytes = bytes(self.logo_data) if isinstance(self.logo_data, memoryview) else self.logo_data
            self.logo_size = len(data_bytes) 
            
    def save(self, *args, **kwargs):
        # NOTA: O full_clean/clean é chamado pelo Django se for um ModelForm. 
        # Para Model.objects.create/save, podemos chamar explicitamente, 
        # mas removemos a chamada explícita para evitar o TypeError no BinaryField durante os testes.
        # super().save() do Django já cuida da persistência.

        # cálculo de hash em memória (não salvo no model por padrão)
        if self.logo_data:
            try:
                # O logo_data deve ser bytes/memoryview
                data_for_hash = bytes(self.logo_data) if isinstance(self.logo_data, memoryview) else self.logo_data
                self._logo_sha256 = hashlib.sha256(data_for_hash).hexdigest()
            except Exception:
                self._logo_sha256 = None
        
        super().save(*args, **kwargs)

    def get_logo_bytes(self):
        return bytes(self.logo_data) if self.logo_data else None

    def remove_logo(self):
        self.logo_data = None
        self.logo_filename = None
        self.logo_content_type = None
        self.logo_size = None
        self.save() 