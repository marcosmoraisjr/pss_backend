# PSS — DBML de Segurança e Operacional

Este documento reúne, em um único arquivo, os modelos **Segurança (Django Core)** e **Operacional (Rifas)**, em sintaxe DBML compatível com dbdiagram.io.

## 1) Segurança — Django Core (auth, contenttypes, admin, sessions, sites)
> Estruturas do `django.contrib`: autenticação, permissões, admin, sessões e sites.  
> Compatível com **dbdiagram.io** (sintaxe DBML).

```dbml
//// =========================================
//// Django Core (auth, contenttypes, admin, sessions, sites)
//// Versão compatível com dbdiagram.io
//// =========================================

//// Função da tabela: Armazena usuários do Django (autenticação, staff/admin, datas de criação/login).
Table auth_user {
  id int [pk, note: 'PK autoincrement']
  password varchar(128)
  last_login timestamptz [null]
  is_superuser bool
  username varchar(150) [unique]
  first_name varchar(150)
  last_name varchar(150)
  email varchar(254)
  is_staff bool
  is_active bool
  date_joined timestamptz
}

//// Função da tabela: Define grupos (funções/roles) para permissões agregadas no Django.
Table auth_group {
  id int [pk]
  name varchar(150) [unique]
}

//// Função da tabela: Mapeia cada Model do Django (app_label+model) para o sistema de permissões.
Table django_content_type {
  id int [pk]
  app_label varchar(100)
  model varchar(100)

  indexes {
    (app_label, model) [unique]
  }
}

//// Função da tabela: Guarda permissões por content_type (add/change/delete/view + custom), com codename único por content type.
Table auth_permission {
  id int [pk]
  name varchar(255)
  content_type_id int [ref: > django_content_type.id]
  codename varchar(100)

  indexes {
    (content_type_id, codename) [unique]
  }
}

//// Função da tabela: Relação N:N entre usuários e grupos (cada linha adiciona um usuário a um grupo).
Table auth_user_groups {
  id int [pk]
  user_id int [ref: > auth_user.id]
  group_id int [ref: > auth_group.id]

  indexes {
    (user_id, group_id) [unique]
  }
}

//// Função da tabela: Relação N:N entre usuários e permissões (permissões diretas ao usuário).
Table auth_user_user_permissions {
  id int [pk]
  user_id int [ref: > auth_user.id]
  permission_id int [ref: > auth_permission.id]

  indexes {
    (user_id, permission_id) [unique]
  }
}

//// Função da tabela: Relação N:N entre grupos e permissões (permissões agregadas por grupo).
Table auth_group_permissions {
  id int [pk]
  group_id int [ref: > auth_group.id]
  permission_id int [ref: > auth_permission.id]

  indexes {
    (group_id, permission_id) [unique]
  }
}

//// Função da tabela: Log do admin do Django (auditoria de ações no admin).
Table django_admin_log {
  id int [pk]
  action_time timestamptz
  object_id text [null]
  object_repr varchar(200)
  action_flag smallint // 1=ADD, 2=CHANGE, 3=DELETE
  change_message text
  content_type_id int [ref: > django_content_type.id, null]
  user_id int [ref: > auth_user.id]
}

//// Função da tabela: Armazena sessões autenticadas dos usuários (server-side sessions).
Table django_session {
  session_key varchar(40) [pk]
  session_data text
  expire_date timestamptz

  indexes {
    (expire_date)
  }
}

//// Função da tabela: Sites/domínios (se usar django.contrib.sites) para multi-site.
Table django_site {
  id int [pk]
  domain varchar(100)
  name varchar(50)
}
```

---

## 2) Operacional — Sistema de Rifas (PostgreSQL / Índices)
> Chaves primárias `bigint`; referências ao `auth_user` nativo (não recriar).  
> Unicidade por sorteio em `pss_raffle_number`: `UNIQUE(raffle_id, number_value)`; reserva com `reserved_by` e `reserved_until`.

```dbml
///////////////////////////////////////////////////////////////
// ========================================= 
// Operacional - Sistema de Rifas (PostgreSQL / UUID / Índices) 
// ========================================= 

//
// Convenções:
// - Tabelas com prefixo pss_
// - NÃO recria auth_user; apenas referencia via FK
// - Garante 1 número único por sorteio com UNIQUE(raffle_id, number_value)
// - Reserva temporária para carrinho: reserved_by, reserved_until
///////////////////////////////////////////////////////////////


///////////////////////////////////////////////////////////////
// Enums (status de domínio)
///////////////////////////////////////////////////////////////
Enum pss_raffle_status {
  DRAFT         // rascunho (não visível)
  ACTIVE        // vendas abertas
  PAUSED        // pausado (sem novas vendas)
  CLOSED        // encerrado (sem vendas; aguardando resultado)
  SETTLED       // finalizado com ganhador definido
  CANCELED      // cancelado
}

Enum pss_number_status {
  AVAILABLE     // disponível para compra
  RESERVED      // reservado (bloqueio temporário)
  SOLD          // vendido
}

Enum pss_order_status {
  PENDING       // criado/aguardando pagamento
  PAID          // pago/confirmado
  CANCELED      // cancelado
  EXPIRED       // expirado (não pago no prazo)
}

Enum pss_payment_status {
  INITIATED     // iniciado no gateway
  CONFIRMED     // confirmado
  FAILED        // falhou
  REFUNDED      // estornado
}


///////////////////////////////////////////////////////////////
// Loteria (fonte do resultado) — opcional, mas útil quando
// o sorteio depende de uma loteria externa (ex.: Loteria Federal)
///////////////////////////////////////////////////////////////
Table pss_lottery as Lottery {
  id               bigint [pk, note: 'PK']
  name             varchar(120) [not null, unique, note: 'Nome da loteria (ex.: Loteria Federal)']
  code             varchar(50) [not null, unique, note: 'Código curto interno (slug)']
  provider         varchar(120) [note: 'Fonte/fornecedor do resultado (API, site oficial, manual, etc.)']
  rules_json       jsonb [note: 'Regras/parametrizações específicas (ex.: formato do resultado)']
  is_active        boolean [not null, default: true]

  created_at       timestamptz [not null, default: `now()`]
  updated_at       timestamptz [not null, default: `now()`]

  Note: 'Cadastro das loterias externas usadas para apurar resultados.'
}

///////////////////////////////////////////////////////////////
// Sorteio/Rifa
// Define o intervalo de números a pré-gerar (ex.: 0 a 5) e preço
///////////////////////////////////////////////////////////////
Table pss_raffle as Raffle {
  id               bigint [pk]
  title            varchar(150) [not null, note: 'Título público da rifa']
  description      text [note: 'Descrição/Regulamento resumido']

  lottery_id       bigint [note: 'FK opcional para a loteria usada na apuração']
  status           pss_raffle_status [not null, default: 'DRAFT']

  number_min       int [not null, default: 0, note: 'Menor número gerado (ex.: 0)']
  number_max       int [not null, note: 'Maior número gerado (ex.: 5) — inclusivo']
  ticket_price_cents bigint [not null, note: 'Preço por bilhete em centavos (inteiro p/ evitar float)']
  max_tickets_per_user int [note: 'Limite de compra por usuário neste sorteio (opcional)']

  sales_start_at   timestamptz [note: 'Início das vendas']
  sales_end_at     timestamptz [note: 'Fim das vendas']
  draw_at          timestamptz [note: 'Data/hora prevista do sorteio/apuração']

  // Resultado apurado (opcional, após SETTLED)
  winning_number   int [note: 'Número vencedor apurado']
  result_payload   jsonb [note: 'Dados crus do resultado (ex.: retorno da API da loteria)']

  created_at       timestamptz [not null, default: `now()`]
  updated_at       timestamptz [not null, default: `now()`]

  Note: 'Define um sorteio de rifa e a faixa de números a serem pré-cadastrados.'
}

Ref: Raffle.lottery_id > Lottery.id


///////////////////////////////////////////////////////////////
// Números/Bilhetes do Sorteio
// Pré-gerados de number_min..number_max para cada Raffle.
// UNIQUE(raffle_id, number_value) garante exclusividade.
// Reserva temporária evita compras simultâneas do mesmo número.
///////////////////////////////////////////////////////////////
Table pss_raffle_number as RaffleNumber {
  id               bigint [pk]
  raffle_id        bigint [not null]
  number_value     int    [not null, note: 'Valor do bilhete (ex.: 0,1,2,3,4,5)']
  status           pss_number_status [not null, default: 'AVAILABLE']

  // Reserva temporária (lock suave para carrinho/checkout)
  reserved_by      int [note: 'FK -> auth_user.id (quem reservou)']
  reserved_until   timestamptz [note: 'Expira a reserva; após isso volta a AVAILABLE via job']

  // Venda efetivada
  sold_to_user_id  int [note: 'FK -> auth_user.id (proprietário após pagamento)']
  order_item_id    bigint [note: 'FK -> pss_order_item.id que concretizou a venda']
  purchased_at     timestamptz [note: 'Momento da conclusão da compra']

  created_at       timestamptz [not null, default: `now()`]
  updated_at       timestamptz [not null, default: `now()`]

  // Chaves/índices
  Indexes {
    (raffle_id, number_value) [unique, name: 'uq_raffle_number_unique', note: 'Garante que o número exista uma única vez por sorteio']
    reserved_until [name: 'ix_raffle_number_reserved_until', note: 'Facilita job de liberação de reservas expiradas']
    sold_to_user_id [name: 'ix_raffle_number_sold_user']
  }

  Note: 'Pool de números por sorteio; suporta reserva e venda segura com unicidade por sorteio.'
}

Ref: RaffleNumber.raffle_id > Raffle.id

// FKs para auth_user (nativo do Django)
Ref: RaffleNumber.reserved_by > auth_user.id
Ref: RaffleNumber.sold_to_user_id > auth_user.id


///////////////////////////////////////////////////////////////
// Pedido (ordem de compra) — carrinho/checkout por usuário
///////////////////////////////////////////////////////////////
Table pss_order as Order {
  id               bigint [pk]
  user_id          int [not null, note: 'FK -> auth_user.id']
  status           pss_order_status [not null, default: 'PENDING']

  total_cents      bigint [not null, default: 0]
  external_ref     varchar(120) [note: 'ID externo (gateway, PSP, PIX txid, etc.)']
  metadata         jsonb [note: 'Dados auxiliares (ex.: IP, agente, campanha)']

  created_at       timestamptz [not null, default: `now()`]
  updated_at       timestamptz [not null, default: `now()`]
  paid_at          timestamptz
  canceled_at      timestamptz
  expires_at       timestamptz [note: 'Prazo para pagamento (PENDING -> EXPIRED)']

  Indexes {
    user_id
    status
    expires_at
  }

  Note: 'Pedido do usuário; agrega itens (números/bilhetes) e estado de pagamento.'
}

// FK para auth_user
Ref: Order.user_id > auth_user.id


///////////////////////////////////////////////////////////////
// Itens do Pedido — cada item representa um bilhete específico
///////////////////////////////////////////////////////////////
Table pss_order_item as OrderItem {
  id               bigint [pk]
  order_id         bigint [not null]
  raffle_id        bigint [not null]
  raffle_number_id bigint [not null, note: 'FK -> pss_raffle_number.id']
  unit_price_cents bigint [not null]
  title_snapshot   varchar(150) [note: 'Título do sorteio no momento da compra (congelado)']

  created_at       timestamptz [not null, default: `now()`]

  // Garante que o mesmo bilhete não entre duas vezes no mesmo pedido
  Indexes {
    (order_id, raffle_number_id) [unique, name: 'uq_orderitem_unique_ticket']
  }

  Note: 'Liga pedido a um bilhete específico; preço é congelado por item.'
}

Ref: OrderItem.order_id > Order.id
Ref: OrderItem.raffle_id > Raffle.id
Ref: OrderItem.raffle_number_id > RaffleNumber.id


///////////////////////////////////////////////////////////////
// Transações/Pagamentos — histórico por pedido (PIX/cartão/etc.)
///////////////////////////////////////////////////////////////
Table pss_payment as Payment {
  id               bigint [pk]
  order_id         bigint [not null]
  status           pss_payment_status [not null, default: 'INITIATED']

  amount_cents     bigint [not null]
  method           varchar(40) [note: 'Ex.: PIX, CREDIT_CARD, BOLETO']
  provider         varchar(80) [note: 'Gateway/PSP']
  provider_txid    varchar(140) [note: 'ID/transação no provedor']
  payload          jsonb [note: 'Webhook/retorno cru do provedor']

  created_at       timestamptz [not null, default: `now()`]
  updated_at       timestamptz [not null, default: `now()`]
  confirmed_at     timestamptz
  refunded_at      timestamptz

  Indexes {
    order_id
    provider_txid [unique, name: 'uq_payment_provider_txid']
  }

  Note: 'Registro de cobrança/pagamento por pedido; pode haver várias tentativas.'
}

Ref: Payment.order_id > Order.id


///////////////////////////////////////////////////////////////
// Notas operacionais (para implementação no Django/DB)
///////////////////////////////////////////////////////////////
// 1) Pré-geração dos bilhetes:
//    - Ao ativar uma rifa (Raffle.status -> ACTIVE), gerar em lote
//      [number_min..number_max] em pss_raffle_number com status = AVAILABLE.
//    - Para seu caso específico (0–5), basta definir number_min=0 e number_max=5.
//
// 2) Reserva de bilhete (checkout):
//    - Setar RaffleNumber.status = RESERVED, reserved_by = auth_user.id,
//      reserved_until = now() + intervalo (ex.: 10 min).
//    - Usar transação + verificação otimista do status para evitar corrida.
//    - Um job periódico deve liberar reservas vencidas
//      (status=RESERVED e reserved_until < now() -> AVAILABLE, nullificar campos de reserva).
//
// 3) Conclusão da compra:
//    - Ao confirmar pagamento: marcar RaffleNumber.status = SOLD,
//      sold_to_user_id = auth_user.id, purchased_at = now(),
//      e gravar order_item_id (para rastreabilidade).
//
// 4) Integridade:
//    - UNIQUE(raffle_id, number_value) garante que cada número exista uma única vez por rifa.
//    - O vínculo SOLD com order_item_id impede reutilização do mesmo número em outro pedido.
//
// 5) Limite por usuário (opcional):
//    - Aplicar na aplicação (service) antes de confirmar um novo SOLD,
//      checando COUNT(*) de SOLD para o par (raffle_id, user_id).
//
// 6) Performance/Índices:
//    - Índices prontos para buscas por reserva expirada, números de um sorteio,
//      e listagens por usuário/pedido.
```
## Observação final
Este documento **poderá exigir ajustes** ao longo do desenvolvimento para **refletir fielmente as necessidades reais e evoluções do domínio e do produto**.