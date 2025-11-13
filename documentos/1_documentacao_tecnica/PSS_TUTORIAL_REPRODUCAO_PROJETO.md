# 🌾 API PSS — Porto Seguro da Sorte (Django + DRF)

Este guia ensina **como reproduzir e rodar o projeto completo do zero**, incluindo:

- Criação do ambiente com **Docker**;
- Configuração do banco e variáveis de ambiente;
- Execução do projeto e criação de superusuário;
- Documentação e boas práticas.

---

## 🧭 Sumário

1. [Visão Geral](#visão-geral)
2. [Estrutura do Projeto](#estrutura-do-projeto)
3. [Convenções e Padrões](#convenções-e-padrões)
4. [Configuração do Ambiente (.env)](#configuração-do-ambiente-env)
5. [Requisitos e Dependências](#requisitos-e-dependências)
6. [Configuração do Docker](#configuração-do-docker)
7. [Execução Passo a Passo](#execução-passo-a-passo)
8. [Acesso e Documentação](#acesso-e-documentação)
9. [Rodando sem Docker (opcional)](#rodando-sem-docker-opcional)
10. [Credenciais de Teste](#credenciais-de-teste)
11. [Boas Práticas e Segurança](#boas-práticas-e-segurança)
12. [Solução de Problemas Comuns](#solução-de-problemas-comuns)

---

## 🔍 Visão Geral

O **Porto Seguro da Sorte (PSS)** é uma aplicação web desenvolvida em **Django + Django REST Framework**, servindo como **backend** de uma plataforma de **sorteios numéricos baseados na Loteria Federal**.

### 🔹 Principais módulos:

1. **Painel Administrativo (Next.js / Admin Django)**

   - Gestão de rifas, vendedores, pedidos e comissões.
   - Relatórios e filtros avançados.
   - Controle de autenticação e permissões.

2. **API de Rifas e Pagamentos**
   - CRUD de rifas e tickets.
   - Checkout via Pix e cartão (futuro).
   - Integração com gateways de pagamento e webhooks.

---

## 📁 Estrutura do Projeto

```
back-end/                     # Diretório raiz do backend Django
├── manage.py                 # Script de gerenciamento do Django (migrações, runserver, etc.)
├── .env                      # Variáveis de ambiente (configurações sensíveis)
├── docker-compose.yml        # Configuração do Docker (banco + API)
├── Dockerfile                # Build da imagem da aplicação
├── requirements.txt          # Lista de dependências Python
│
├── app/                      # Projeto principal (configurações globais do Django)
│   ├── settings.py           # Configurações gerais do projeto (DB, apps, middlewares, etc.)
│   ├── urls.py               # Rotas globais da aplicação
│   ├── wsgi.py               # Interface WSGI (deploy com Gunicorn)
│   └── asgi.py               # Interface ASGI (para uso com Daphne/Channels)
│
├── app_core/                 # App base (núcleo comum do sistema)
│   ├── apps.py               # Configuração do app_core (AppConfig)
│   ├── health.py             # Endpoint de verificação de saúde /status
│   └── ...                   # Outros utilitários (ex: middlewares, helpers, tasks)
│
├── app_raffles/              # App de domínio responsável pelas Rifas e Sorteios
│   ├── models.py             # Modelos de banco (Raffle, Ticket, Order, Payment, etc.)
│   ├── admin.py              # Configurações do Django Admin para gerenciamento
│   ├── services/             # Lógica de negócio desacoplada (serviços)
│   │   ├── checkout.py       # Processamento de pedidos e pagamentos
│   │   ├── draw.py           # Execução e registro dos sorteios
│   │   └── commission.py     # Cálculo e controle de comissões de vendedores
│   ├── serializers.py        # (opcional) Serialização de modelos para API
│   ├── views.py              # (opcional) Endpoints e controladores REST
│   ├── urls.py               # (opcional) Rotas específicas do app_raffles
│   └── ...                   # Outras implementações relacionadas às rifas
│
└── static/                   # Arquivos estáticos da aplicação (CSS, JS, imagens)
    ├── css/                  # Estilos customizados do painel/admin
    ├── js/                   # Scripts JS adicionais (caso existam)
    └── images/               # Logos, ícones e assets gráficos
```

---

## 📐 Convenções e Padrões

| Elemento               | Convenção                | Exemplo                   |
| ---------------------- | ------------------------ | ------------------------- |
| **Pacotes Python**     | minúsculo_com_underscore | `app_raffles`, `app_core` |
| **Projeto Django**     | `app`                    | pasta principal           |
| **Banco**              | `pss_db`                 | PostgreSQL                |
| **Tabelas de domínio** | `pss_<entidade>`         | `pss_raffle`, `pss_order` |
| **Schema padrão**      | `public`                 | —                         |

> ⚙️ Caso queira schema próprio:  
> `OPTIONS: {'options': '-c search_path=app,public'}` e ajuste `db_table`.

---

## 🔐 Configuração do Ambiente (.env)

Crie o arquivo `.env` na raiz do projeto (`back-end/`):

```ini
# Django
SECRET_KEY=troque_esta_chave
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

# Banco de Dados
DB_NAME=pss_db
DB_USER=pss_user
DB_PASSWORD=pss_password_123
DB_HOST=db
DB_PORT=5432

# CORS (frontend local)
CORS_ALLOWED_ORIGINS=http://localhost:3000

EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.mail.yahoo.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_HOST_USER=EMAIL_DO_CLIENTE
EMAIL_HOST_PASSWORD=SENHA_DO_EMAIL_DO_CLIENTE  # use App Password do Yahoo, não a senha normal
DEFAULT_FROM_EMAIL=Porto Seguro da Sorte <EMAIL_DO_CLIENTE>
```

> 🚫 **Nunca** envie o `.env` ao GitHub.  
> Inclua-o em `.gitignore`.

---

## 🧰 Requisitos e Dependências

- **Docker** e **Docker Compose**
- (Opcional) Python 3.11+ e pip (para execução manual)
- PostgreSQL 15+

📦 `requirements.txt`:

```txt
Django>=5.0
djangorestframework
django-cors-headers
drf-yasg
psycopg2-binary
django-environ
djangorestframework-simplejwt
django-jazzmin
```

---

## 🐳 Configuração do Docker

### 🧱 `Dockerfile`

```dockerfile
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update && apt-get install -y build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

### ⚙️ `docker-compose.yml`

```yaml
services:
  db:
    image: postgres:15
    container_name: pss_db
    environment:
      POSTGRES_DB: ${DB_NAME:-pss_db}
      POSTGRES_USER: ${DB_USER:-pss_user}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-pss_password_123}
    ports:
      - "5432:5432"
    volumes:
      - pss_pgdata:/var/lib/postgresql/data
    healthcheck:
      test:
        [
          "CMD-SHELL",
          "pg_isready -U ${DB_USER:-pss_user} -d ${DB_NAME:-pss_db}",
        ]
      interval: 5s
      timeout: 5s
      retries: 5

  web:
    build: .
    container_name: pss_api
    env_file: .env
    depends_on:
      db:
        condition: service_healthy
    ports:
      - "8000:8000"
    volumes:
      - .:/app
    command: >
      sh -c "
        python manage.py migrate &&
        python manage.py runserver 0.0.0.0:8000
      "

volumes:
  pss_pgdata:
```

---

## ⚡ Execução Passo a Passo

### 1️⃣ Clone o Repositório

```bash
git clone https://github.com/marcosmoraisjr/app-backend.git
cd app-backend
```

### 2️⃣ Configure o `.env`

Copie e ajuste conforme instruções acima.

### 3️⃣ Suba os containers

```bash
docker compose up -d --build
```

### 4️⃣ Crie e aplique migrações

```bash
docker compose exec web python manage.py migrate
```

### 5️⃣ Crie um superusuário

```bash
docker compose exec web python manage.py createsuperuser
```

### 6️⃣ Acesse o projeto

| Recurso      | URL                                   |
| ------------ | ------------------------------------- |
| Admin Django | http://localhost:8000/admin/          |
| Swagger API  | http://localhost:8000/api/v1/swagger/ |

---

## 🧪 Rodando sem Docker (opcional)

```bash
python -m venv .venv
source .venv/bin/activate  # ou .venv\Scripts\activate no Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

---

## 🔐 Credenciais de Teste

| Tipo    | Valor            |
| ------- | ---------------- |
| Usuário | `admin`          |
| Senha   | `admin@123A`     |
| Banco   | `pss_db`         |
| Host    | `localhost:5432` |

---

## 🛡️ Boas Práticas e Segurança

- Defina `DEBUG=False` em produção.
- Troque `SECRET_KEY` e mantenha-a fora do repositório.
- Use `gunicorn` ou `daphne` + Nginx em deploy.
- Configure `CSRF_TRUSTED_ORIGINS` e `CORS_ALLOWED_ORIGINS` corretamente.
- Faça backup do volume `pss_pgdata`.

---

## 🧯 Solução de Problemas Comuns

| Problema                    | Causa                       | Solução                                            |
| --------------------------- | --------------------------- | -------------------------------------------------- |
| Erro de conexão ao banco    | DB ainda inicializando      | `docker compose logs db` e aguarde ficar “healthy” |
| Migrações falhando          | Banco ou usuário incorretos | Verifique credenciais no `.env`                    |
| Admin não acessível         | Porta ocupada               | Libere a porta 8000 ou altere no compose           |
| CORS bloqueando requisições | Origem não permitida        | Ajuste `CORS_ALLOWED_ORIGINS`                      |

---

## 📜 Créditos

**Porto Seguro da Sorte (PSS)** — Sistema de Rifas Inteligentes.  
Desenvolvido em **Django + DRF + PostgreSQL**, sob liderança de **Marcos Morais** (Engenheiro de Software / Gerente de Projetos).  
Documentação técnica atualizada em **novembro de 2025**.

## Observação final

Este documento **poderá exigir ajustes** ao longo do desenvolvimento para **refletir fielmente as necessidades reais e evoluções do domínio e do produto**.
