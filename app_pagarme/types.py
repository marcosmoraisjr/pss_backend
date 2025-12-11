"""
Tipagens type-safe para a API Pagar.me v5.

Este módulo define os tipos para requests e responses da API Pagar.me,
garantindo type safety em toda a integração.
"""

from typing import TypedDict, Literal, NotRequired


# =============================================================================
# TIPOS AUXILIARES
# =============================================================================


class PhoneDict(TypedDict, total=False):
    """Estrutura de telefone."""

    country_code: str  # Código do país (apenas numérico)
    area_code: str  # Código da área (apenas numérico)
    number: str  # Número do telefone (apenas numérico)


class PhonesDict(TypedDict, total=False):
    """Telefones do cliente."""

    home_phone: PhoneDict
    mobile_phone: PhoneDict


class AddressDict(TypedDict, total=False):
    """Endereço."""

    country: str  # Código ISO 3166-1 alpha-2 (2 dígitos)
    state: str  # Código ISO 3166-2
    city: str
    zip_code: str  # Apenas numérico
    line_1: str  # Número, Rua, Bairro (separados por vírgula)
    line_2: str  # Complemento, referências


class BillingAddressDict(TypedDict, total=False):
    """Endereço de cobrança."""

    line_1: str  # Número, Rua, Bairro (max 256 chars)
    line_2: str  # Complemento (max 128 chars)
    zip_code: str  # CEP (max 16 chars)
    city: str  # Max 64 chars
    state: str  # Código ISO 3166-2
    country: str  # Código ISO 3166-1 alpha-2


# =============================================================================
# TIPOS DE CUSTOMER (CLIENTE)
# =============================================================================


class CustomerRequestDict(TypedDict, total=False):
    """Dados do cliente para criação de pedido."""

    name: str  # Required. Max 64 chars
    type: Literal["individual", "company"]  # Obrigatório se document enviado
    email: str  # Max 64 chars
    code: str  # Referência no sistema da loja. Max 52 chars
    document: str  # CPF/CNPJ (max 16) ou PASSAPORTE (max 50)
    document_type: Literal["CPF", "CNPJ", "PASSPORT"]
    gender: Literal["male", "female"]
    address: AddressDict
    phones: PhonesDict
    birthdate: str  # Formato date
    metadata: dict


class CustomerResponseDict(TypedDict, total=False):
    """Dados do cliente retornados pela API."""

    id: str
    name: str
    email: str
    delinquent: bool
    created_at: str
    updated_at: str
    phones: PhonesDict


# =============================================================================
# TIPOS DE ITEMS (ITENS DO PEDIDO)
# =============================================================================


class ItemRequestDict(TypedDict, total=False):
    """Item do pedido para criação."""

    amount: int  # Valor unitário em centavos. Obrigatoriamente > 0
    description: str
    quantity: int
    code: str  # Required. Código do item no sistema da loja


class ItemResponseDict(TypedDict, total=False):
    """Item do pedido retornado pela API."""

    id: str
    type: str
    description: str
    amount: int
    quantity: int
    status: str
    created_at: str
    updated_at: str


# =============================================================================
# TIPOS DE SHIPPING (ENTREGA)
# =============================================================================


class ShippingDict(TypedDict, total=False):
    """Dados de entrega."""

    amount: int  # Valor em centavos
    description: str
    recipient_name: str
    recipient_phone: str
    address: AddressDict


# =============================================================================
# TIPOS DE PAGAMENTO - CARTÃO DE CRÉDITO
# =============================================================================


class CardDict(TypedDict, total=False):
    """Dados do cartão de crédito."""

    number: str  # Required. Entre 13 e 19 caracteres
    holder_name: str  # Required. Max 64 chars (sem caracteres especiais/números)
    holder_document: str  # CPF/CNPJ. Obrigatório para voucher
    exp_month: int  # Required. 1 a 12
    exp_year: int  # Required. yy ou yyyy
    cvv: str  # 3 ou 4 caracteres
    brand: str  # Elo, Mastercard, Visa, Amex, Hipercard, Alelo, Ticket, VR, Pluxee
    label: str
    billing_address_id: str  # Max 36 chars
    billing_address: BillingAddressDict


class NetworkTokenDict(TypedDict, total=False):
    """Token de bandeira."""

    number: str  # Entre 13 e 19 caracteres
    holder_name: str  # Max 64 chars
    exp_month: int  # 1 a 12
    exp_year: int  # yy ou yyyy
    cryptograms: str  # Base64


class CreditCardPaymentDict(TypedDict, total=False):
    """Dados de pagamento com cartão de crédito."""

    operation_type: Literal["auth_and_capture", "auth_only", "pre_auth"]
    installments: int
    statement_descriptor: str  # Max 22 (Gateway) ou 13 (PSP)
    card: CardDict
    card_id: str  # ID de cartão salvo
    card_token: str  # Token do checkout transparente
    network_token: NetworkTokenDict
    recurrence_cycle: Literal["first", "subsequent"]
    initiated_type: Literal[
        "partial_shipment", "related_or_delayed_charge", "no_show", "retry"
    ]
    recurrence_model: Literal["standing_order", "instalment", "subscription"]


# =============================================================================
# TIPOS DE PAGAMENTO - PIX
# =============================================================================


class PixAdditionalInfoDict(TypedDict, total=False):
    """Informações adicionais do PIX."""

    Name: str
    Value: str


class PixPaymentDict(TypedDict, total=False):
    """Dados de pagamento com PIX."""

    expires_in: int  # Segundos até expiração
    expires_at: str  # Data de expiração (YYYY-MM-DDThh:mm:ss)
    additional_information: PixAdditionalInfoDict


# =============================================================================
# TIPOS DE PAGAMENTO - BOLETO
# =============================================================================


class InterestDict(TypedDict, total=False):
    """Juros do boleto."""

    days: int  # Required
    type: Literal["flat", "percentage"]  # Required
    amount: str  # Required. Valor ou porcentagem


class FineDict(TypedDict, total=False):
    """Multa do boleto."""

    days: int  # Required
    type: Literal["flat", "percentage"]  # Required
    amount: int  # Required. Valor ou porcentagem


class BoletoPaymentDict(TypedDict, total=False):
    """Dados de pagamento com boleto."""

    bank: Literal["001", "033", "237", "341", "745", "104"]
    instructions: str  # Max 256 chars
    due_at: str  # Data de vencimento
    nosso_numero: str
    type: Literal["DM", "BDP"]  # Duplicata Mercantil ou Boleto de Proposta
    document_number: str  # Max 16 chars
    interest: InterestDict
    fine: FineDict


# =============================================================================
# TIPOS DE PAGAMENTO - SPLIT
# =============================================================================


class SplitOptionsDict(TypedDict, total=False):
    """Opções de split."""

    charge_processing_fee: bool  # Cobrar taxa da transação
    charge_remainder_fee: bool  # Receber restante dos recebíveis
    liable: bool  # Responsável por chargeback


class SplitDict(TypedDict, total=False):
    """Regra de split."""

    amount: int  # Valor destinado ao recebedor
    recipient_id: str  # Formato: rp_XXXXXXXXXXXXXXXX
    type: Literal["flat", "percentage"]
    options: SplitOptionsDict


# =============================================================================
# TIPOS DE PAGAMENTO (CONSOLIDADO)
# =============================================================================


class PaymentRequestDict(TypedDict, total=False):
    """Dados de pagamento para criação de pedido."""

    payment_method: Literal[
        "credit_card", "boleto", "voucher", "bank_transfer", "pix", "checkout", "cash"
    ]
    credit_card: CreditCardPaymentDict
    pix: PixPaymentDict
    boleto: BoletoPaymentDict
    amount: int  # Valor em centavos
    split: list[SplitDict]


# =============================================================================
# TIPOS DE RESPONSE - TRANSAÇÕES
# =============================================================================


class GatewayErrorDict(TypedDict, total=False):
    """Erro do gateway."""

    message: str


class GatewayResponseDict(TypedDict, total=False):
    """Resposta do gateway."""

    code: str
    errors: list[GatewayErrorDict]


class CardResponseDict(TypedDict, total=False):
    """Cartão retornado pela API."""

    id: str
    first_six_digits: str
    last_four_digits: str
    brand: str
    holder_name: str
    exp_month: int
    exp_year: int
    status: str
    type: str
    created_at: str
    updated_at: str
    billing_address: BillingAddressDict


class NetworkTokenResponseDict(TypedDict, total=False):
    """Network Token retornado pela API."""

    id: str
    first_six_digits: str
    last_four_digits: str
    brand: str
    holder_name: str
    exp_month: int
    exp_year: int
    created_at: str
    updated_at: str
    status: str
    billing_address: BillingAddressDict


class LastTransactionDict(TypedDict, total=False):
    """Última transação de uma charge."""

    operation_key: str
    id: str
    transaction_type: str
    gateway_id: str
    amount: int
    status: str
    success: bool
    installments: int
    installment_type: str
    statement_descriptor: str
    acquirer_name: str
    acquirer_tid: str
    acquirer_nsu: str
    acquirer_auth_code: str
    acquirer_message: str
    acquirer_return_code: str
    entry_mode: str
    operation_type: str
    card: CardResponseDict
    network_token: NetworkTokenResponseDict
    payment_type: str
    created_at: str
    updated_at: str
    gateway_response: GatewayResponseDict


class ChargeResponseDict(TypedDict, total=False):
    """Charge (cobrança) retornada pela API."""

    id: str
    code: str
    amount: int
    paid_amount: int
    status: str
    currency: str
    payment_method: str
    paid_at: str
    created_at: str
    updated_at: str
    customer: CustomerResponseDict
    last_transaction: LastTransactionDict


# =============================================================================
# TIPOS DE ORDER (PEDIDO)
# =============================================================================


class OrderRequestDict(TypedDict, total=False):
    """Request para criação de pedido."""

    code: str  # Referência do pedido no sistema da loja
    customer: CustomerRequestDict  # Obrigatório se customer_id não informado
    customer_id: str  # Obrigatório se customer não informado
    items: list[ItemRequestDict]  # Required
    shipping: ShippingDict
    payments: list[PaymentRequestDict]  # Required
    closed: bool  # Se o pedido será criado aberto ou fechado
    ip: str  # IPv4 ou IPv6
    session_id: str
    antifraud_enabled: bool


class OrderResponseDict(TypedDict, total=False):
    """Response de pedido."""

    id: str
    code: str
    amount: int
    currency: str
    closed: bool
    items: list[ItemResponseDict]
    customer: CustomerResponseDict
    status: str
    created_at: str
    updated_at: str
    closed_at: str
    charges: list[ChargeResponseDict]


# =============================================================================
# TIPOS DE ERRO
# =============================================================================


class ErrorDetailDict(TypedDict, total=False):
    """Detalhe de erro de validação."""

    field: str
    messages: list[str]


class ErrorResponseDict(TypedDict, total=False):
    """Response de erro da API."""

    message: str
    errors: dict[str, list[str]]  # campo -> lista de mensagens


# =============================================================================
# TIPOS AUXILIARES PARA O CLIENTE
# =============================================================================

OrderStatus = Literal["pending", "paid", "canceled", "failed"]
PaymentMethod = Literal[
    "credit_card", "boleto", "voucher", "bank_transfer", "pix", "checkout", "cash"
]
CustomerType = Literal["individual", "company"]
DocumentType = Literal["CPF", "CNPJ", "PASSPORT"]
