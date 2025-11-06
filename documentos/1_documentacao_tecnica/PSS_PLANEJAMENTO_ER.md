# PSS — Planejamento do ER (Entidade‑Relacionamento)

Este documento organiza o **planejamento lógico do ER** do projeto, cobrindo:
- **A)** Segurança — _padrão do Django_ (autenticação, permissões, sessões, admin e sites);
- **B)** Domínio do **Sistema de Rifas** (loterias, rifas, números/bilhetes, pedidos, itens e pagamentos).

> **Banco alvo:** PostgreSQL  
> **Integração:** Django + Django REST Framework  
> **Chaves:** `bigint` para domínio; `int` para tabelas core do Django.  
> **Usuários:** Reutiliza `auth_user` (não recriar).

---

## A) ER — Segurança (padrão do Django)

### Objetivo
Fornecer autenticação, autorização e auditoria de forma **nativa** com os apps `django.contrib`:
- `auth` (usuários, grupos, permissões),
- `contenttypes` (tabela de modelos para o sistema de permissões),
- `sessions` (sessões no servidor),
- `admin` (log de ações),
- `sites` (multi‑site, opcional).

### Entidades e principais campos
- **auth_user** (`id`, `username`, `email`, `is_active`, `is_staff`, `is_superuser`, `password`, `last_login`, `date_joined`)
- **auth_group** (`id`, `name`)
- **django_content_type** (`id`, `app_label`, `model`)
- **auth_permission** (`id`, `name`, `content_type_id`, `codename`)
- **auth_user_groups** (N:N entre `auth_user` e `auth_group` — unique por par)
- **auth_user_user_permissions** (N:N entre `auth_user` e `auth_permission` — unique por par)
- **auth_group_permissions** (N:N entre `auth_group` e `auth_permission` — unique por par)
- **django_session** (`session_key` PK, `session_data`, `expire_date`)
- **django_admin_log** (auditoria: `action_time`, `user_id`, `content_type_id`, `action_flag`, `change_message`, `object_id/object_repr`)
- **django_site** (opcional: `domain`, `name`)

### Regras e observações
- **Autorização por camadas**: permissões podem ser aplicadas **diretamente ao usuário** ou herdadas via **grupos**.
- **Auditoria**: o admin registra ações de inclusão/alteração/exclusão em `django_admin_log`.
- **Sessões**: armazenadas em `django_session`; expiração deve ser configurada (ex.: 30 min) via `SESSION_COOKIE_AGE` e/ou middlewares.
- **Indices**: garantem unicidade (`username`, `group.name`, (`content_type_id`, `codename`)) e performance em `expire_date` para limpeza periódica.

### Diagrama ER (Mermaid)
```mermaid
erDiagram
  AUTH_USER {
    int id PK
    varchar username UK
    varchar email
    bool is_active
    bool is_staff
    bool is_superuser
    varchar password
    timestamptz last_login
    timestamptz date_joined
  }

  AUTH_GROUP {
    int id PK
    varchar name UK
  }

  DJANGO_CONTENT_TYPE {
    int id PK
    varchar app_label
    varchar model
  }

  AUTH_PERMISSION {
    int id PK
    int content_type_id FK
    varchar name
    varchar codename
  }

  AUTH_USER_GROUPS {
    int id PK
    int user_id FK
    int group_id FK
  }

  AUTH_USER_USER_PERMISSIONS {
    int id PK
    int user_id FK
    int permission_id FK
  }

  AUTH_GROUP_PERMISSIONS {
    int id PK
    int group_id FK
    int permission_id FK
  }

  DJANGO_SESSION {
    varchar session_key PK
    text session_data
    timestamptz expire_date
  }

  DJANGO_ADMIN_LOG {
    int id PK
    timestamptz action_time
    text object_id
    varchar object_repr
    smallint action_flag
    text change_message
    int content_type_id FK
    int user_id FK
  }

  DJANGO_SITE {
    int id PK
    varchar domain
    varchar name
  }

  AUTH_PERMISSION }o--|| DJANGO_CONTENT_TYPE : "content_type_id"
  AUTH_USER_GROUPS }o--|| AUTH_USER : "user_id"
  AUTH_USER_GROUPS }o--|| AUTH_GROUP : "group_id"
  AUTH_USER_USER_PERMISSIONS }o--|| AUTH_USER : "user_id"
  AUTH_USER_USER_PERMISSIONS }o--|| AUTH_PERMISSION : "permission_id"
  AUTH_GROUP_PERMISSIONS }o--|| AUTH_GROUP : "group_id"
  AUTH_GROUP_PERMISSIONS }o--|| AUTH_PERMISSION : "permission_id"
  DJANGO_ADMIN_LOG }o--|| DJANGO_CONTENT_TYPE : "content_type_id"
  DJANGO_ADMIN_LOG }o--|| AUTH_USER : "user_id"
```

### Integração com o domínio
- Todas as FKs do domínio que precisam de “usuário” devem apontar para **`auth_user.id`**.
- Use o **Django Admin + Jazzmin** para governança rápida (CRUD, auditoria) e **DRF** para expor APIs autenticadas.

---

## B) ER — Domínio do sistema de rifas

### Objetivo
Modelar o ciclo completo de uma rifa: **cadastro**, **pré‑geração de bilhetes**, **reserva**, **venda**, **pagamento** e **apuração** (com suporte opcional a loterias externas).

### Entidades e principais campos
- **pss_lottery (Lottery)**: `id`, `name`, `code`, `provider`, `rules_json`, `is_active`, `created_at/updated_at`  
  _Cadastro da loteria/fonte de resultado (opcional)._
- **pss_raffle (Raffle)**: `id`, `title`, `description`, `lottery_id?`, `status`, `number_min`, `number_max`, `ticket_price_cents`, `max_tickets_per_user?`, `sales_start_at`, `sales_end_at`, `draw_at`, `winning_number?`, `result_payload?`, `created_at/updated_at`  
  _Define a rifa e a faixa de números a pré‑gerar._
- **pss_raffle_number (RaffleNumber)**: `id`, `raffle_id`, `number_value`, `status`, `reserved_by? (auth_user)`, `reserved_until?`, `sold_to_user_id? (auth_user)`, `order_item_id?`, `purchased_at?`, `created_at/updated_at`  
  _Pool de bilhetes por rifa; suporta **reserva temporária** e **venda**._
- **pss_order (Order)**: `id`, `user_id (auth_user)`, `status`, `total_cents`, `external_ref?`, `metadata?`, `created_at/updated_at`, `paid_at?`, `canceled_at?`, `expires_at?`  
  _Pedido/carrinho do usuário._
- **pss_order_item (OrderItem)**: `id`, `order_id`, `raffle_id`, `raffle_number_id`, `unit_price_cents`, `title_snapshot`, `created_at`  
  _Vincula o pedido a um bilhete específico (preço congelado por item)._ 
- **pss_payment (Payment)**: `id`, `order_id`, `status`, `amount_cents`, `method`, `provider`, `provider_txid (UK)`, `payload?`, `created_at/updated_at`, `confirmed_at?`, `refunded_at?`  
  _Histórico de cobranças/pagamentos por pedido._

### Regras de negócio (essenciais)
1. **Pré‑geração de bilhetes**: ao ativar a rifa (`status=ACTIVE`), gerar `[number_min..number_max]` em `pss_raffle_number` com `status=AVAILABLE`.
2. **Unicidade por rifa**: índice `UNIQUE(raffle_id, number_value)` impede duplicação do mesmo número numa mesma rifa.
3. **Reserva** (checkout): setar `status=RESERVED`, `reserved_by`, `reserved_until = now() + T`; liberar via job se vencida.
4. **Compra** (pagamento confirmado): setar `status=SOLD`, `sold_to_user_id`, `purchased_at`, `order_item_id` (rastreabilidade).
5. **Limite de compra por usuário** (opcional): checar contagem de bilhetes **SOLD** por (`raffle_id`, `user_id`).
6. **Auditoria e reconciliação**: toda transição de pagamento deve deixar rastro em `pss_payment`; `provider_txid` é **único**.
7. **Janela de venda**: respeitar `sales_start_at` ≤ _agora_ ≤ `sales_end_at` (bloquear fora do período).
8. **Apuração** (opcional via loteria): persistir `winning_number` e `result_payload` (para prova/validação).

### Índices e performance
- `pss_raffle_number`: `(raffle_id, number_value)` **UK**; `reserved_until` (liberação de reservas expiradas); `sold_to_user_id` (listagens do usuário).
- `pss_order`: `user_id`, `status`, `expires_at` (limpeza de pendências e expiração de carrinho).
- `pss_payment`: `order_id`, `provider_txid` **UK** (idempotência de callback/webhook).

### Diagrama ER (Mermaid)
```mermaid
erDiagram
  AUTH_USER {
    int id PK
  }

  PSS_LOTTERY {
    bigint id PK
    varchar name
    varchar code
    varchar provider
    jsonb rules_json
    bool is_active
    timestamptz created_at
    timestamptz updated_at
  }

  PSS_RAFFLE {
    bigint id PK
    varchar title
    text description
    bigint lottery_id FK
    varchar status
    int number_min
    int number_max
    bigint ticket_price_cents
    int max_tickets_per_user
    timestamptz sales_start_at
    timestamptz sales_end_at
    timestamptz draw_at
    int winning_number
    jsonb result_payload
    timestamptz created_at
    timestamptz updated_at
  }

  PSS_RAFFLE_NUMBER {
    bigint id PK
    bigint raffle_id FK
    int number_value
    varchar status
    int reserved_by FK
    timestamptz reserved_until
    int sold_to_user_id FK
    bigint order_item_id FK
    timestamptz purchased_at
    timestamptz created_at
    timestamptz updated_at
  }

  PSS_ORDER {
    bigint id PK
    int user_id FK
    varchar status
    bigint total_cents
    varchar external_ref
    jsonb metadata
    timestamptz created_at
    timestamptz updated_at
    timestamptz paid_at
    timestamptz canceled_at
    timestamptz expires_at
  }

  PSS_ORDER_ITEM {
    bigint id PK
    bigint order_id FK
    bigint raffle_id FK
    bigint raffle_number_id FK
    bigint unit_price_cents
    varchar title_snapshot
    timestamptz created_at
  }

  PSS_PAYMENT {
    bigint id PK
    bigint order_id FK
    varchar status
    bigint amount_cents
    varchar method
    varchar provider
    varchar provider_txid
    jsonb payload
    timestamptz created_at
    timestamptz updated_at
    timestamptz confirmed_at
    timestamptz refunded_at
  }

  %% Relações
  PSS_RAFFLE }o--|| PSS_LOTTERY : "lottery_id"
  PSS_RAFFLE_NUMBER }o--|| PSS_RAFFLE : "raffle_id"
  PSS_RAFFLE_NUMBER }o--|| AUTH_USER : "reserved_by"
  PSS_RAFFLE_NUMBER }o--|| AUTH_USER : "sold_to_user_id"
  PSS_ORDER }o--|| AUTH_USER : "user_id"
  PSS_ORDER_ITEM }o--|| PSS_ORDER : "order_id"
  PSS_ORDER_ITEM }o--|| PSS_RAFFLE : "raffle_id"
  PSS_ORDER_ITEM }o--|| PSS_RAFFLE_NUMBER : "raffle_number_id"
  PSS_PAYMENT }o--|| PSS_ORDER : "order_id"
```

### Fluxo resumido (happy‑path)
1. **Criação da rifa** como **DRAFT** → definir faixa `[min..max]`, preço e janelas de venda.
2. **Ativação**: status **ACTIVE** → pré‑gerar bilhetes.
3. **Reserva**: usuário adiciona número ao carrinho → `RESERVED` com `reserved_until`.
4. **Pagamento**: gateway confirma → pedido **PAID**, número **SOLD** e `purchased_at` registrado.
5. **Apuração** (se usar loteria) → salvar `winning_number` e o `result_payload`.
6. **Relatórios**: listar vendidos por rifa/usuário; conciliar pagamentos via `provider_txid`.

### Boas práticas de implementação
- Use **transações** no checkout e no “marcar como vendido” para evitar corridas.
- Valide sempre a janela (`sales_start_at`/`sales_end_at`) no serviço de compra.
- Processe **webhooks** de pagamento com **idempotência** (chave `provider_txid`).
- Tenha um **job periódico** para liberar reservas expiradas e expirar carrinhos.
- No DRF, exponha **endpoints idempotentes** para confirmação de pagamento e **paginação** para listagens de bilhetes.

---

## Observação final
Este documento **poderá exigir ajustes** ao longo do desenvolvimento para **refletir fielmente as necessidades reais e evoluções do domínio e do produto**.
