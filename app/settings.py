# app/settings.py
import os
from pathlib import Path
from dotenv import load_dotenv
from urllib.parse import urlparse, parse_qsl
from datetime import timedelta
from django.utils.translation import gettext_lazy as _

# ===== 1. Idiomas =====
LANGUAGES = [
    ("pt-br", _("Português")),
    ("en", _("English")),
]

# ===== 2. Carregamento de Ambiente =====
# Carrega variáveis do sistema e do arquivo .env na raiz do projeto
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv()         # tenta carregar do ambiente
load_dotenv(BASE_DIR / ".env")  # força carregar do arquivo .env

# ===== 3. Helpers =====
def env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name, str(default))
    return str(val).strip().lower() in {"1", "true", "t", "yes", "y", "on"}

def split_csv(name: str, default: str = ""):
    raw = os.getenv(name, default)
    return [x.strip() for x in raw.split(",") if x.strip()]

def _as_str(v):
    if isinstance(v, (bytes, bytearray)):
        return v.decode()
    return v

# ===== 4. Segurança e Hosts =====
SECRET_KEY = os.getenv("SECRET_KEY", "unsafe_dev_key")
DEBUG = env_bool("DEBUG", True)

# ===== 4.1 Chaves de Integração =====
PAGARME_SECRET_KEY = os.getenv("PAGARME_SECRET_KEY", "")

ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,.vercel.app").split(",") if h.strip()]

_csrf = os.getenv("CSRF_TRUSTED_ORIGINS", "https://*.vercel.app")
CSRF_TRUSTED_ORIGINS = [
    f"https://{d.strip()}" if not d.startswith("https://") else d.strip()
    for d in _csrf.split(",") if d.strip()
]
# Fallback amigável para DEV
if DEBUG and not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

# ===== 5. Application Definition =====
INSTALLED_APPS = [
    # 1. Tema/Admin (Jazzmin deve vir antes do admin padrão)
    "jazzmin",

    # 2. Apps Django Padrão
    "django.contrib.admin",               # Admin padrão do Django
    "django.contrib.auth",                # Sistema de autenticação
    "django.contrib.contenttypes",        # Tipos de conteúdo (necessário para permissões)
    "django.contrib.sessions",            # Controle de sessões
    "django.contrib.messages",            # Framework de mensagens
    "django.contrib.staticfiles",         # Gerenciamento de arquivos estáticos

    # 3. Bibliotecas de Terceiros
    "corsheaders",                        # Controle de CORS
    "whitenoise.runserver_nostatic",      # WhiteNoise para servir arquivos estáticos
    "rest_framework",                     # APIs REST/CRUD
    "rest_framework_simplejwt",           # JWT Authentication
    "rest_framework_simplejwt.token_blacklist",  # Blacklist de tokens JWT
    "drf_yasg",                           # Documentação Swagger/OpenAPI
    "simple_history",

    # 4. Apps de Domínio
    "app_core",                           # Configurações gerais e utilitários
    "app_dashboard",                      # Métricas e gráficos
    "app_orders",                         # Gestão de pedidos
    "app_raffles",                        # Gestão de sorteios
    'app_company',                        # Gestão da empersa dona do sistema de rifa
    "app_metrics",                        # Métricas(Dimitri)
    "app_pagarme",                        # Integração com gateway Pagar.me
   # "app_audit",

    # 5. Users (Deve ser o último para garantir overrides corretos)
    "app_auth",                           # Autenticação personalizada
    "app_users",                          # Gestão de usuários
    # "app_users.apps.AppUsersConfig",    # Alternativa caso use AppConfig customizado
]

# ===== 6. Middlewares =====
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",        # Sempre primeiro para CORS
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",   # Logo após Security
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "app_core.middleware.ApiExceptionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
]

# ===== 7. URLs / Templates / WSGI =====
ROOT_URLCONF = "app.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.static",
            ],
        },
    },
]

WSGI_APPLICATION = "app.wsgi.application"

# ===== 8. Banco de Dados =====
tmpPostgres = urlparse(os.getenv("DATABASE_URL", ""))

if tmpPostgres.scheme:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _as_str(tmpPostgres.path).lstrip("/"),
            "USER": _as_str(tmpPostgres.username) or "",
            "PASSWORD": _as_str(tmpPostgres.password) or "",
            "HOST": _as_str(tmpPostgres.hostname) or "",
            "PORT": str(tmpPostgres.port) if tmpPostgres.port else "",
            "OPTIONS": dict(parse_qsl(_as_str(tmpPostgres.query) or "")),
        }
    }
else:
    # Fallback para SQLite se não houver DATABASE_URL definida
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# ===== 9. Validação de Senha =====
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ===== 10. i18n / Timezone =====
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Bahia"
USE_I18N = True
USE_TZ = True
USE_L10N = False

DATE_FORMAT = "d/m/Y"
DATETIME_FORMAT = "d/m/Y H:i"
# Django Admin
DATE_INPUT_FORMATS = ["%d/%m/%Y"]
DATETIME_INPUT_FORMATS = ["%d/%m/%Y %H:%M"]

# ===== 11. Arquivos Estáticos =====
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

_static_dir = BASE_DIR / "static"
if _static_dir.exists():
    STATICFILES_DIRS = [_static_dir]
else:
    STATICFILES_DIRS = []

# ===== 11.b Arquivos de Mídia (IMAGENS / UPLOADS) =====
# Importante: necessário para exibir ImageField.image.url corretamente no admin/desenvolvimento
MEDIA_URL = os.getenv("MEDIA_URL", "/media/")
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(BASE_DIR / "media")))

# Se você usa um storage externo (S3, GCS), substitua a linha abaixo.
# DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"

# ===== 12. Configurações do Jazzmin (Ícones Corrigidos: Pedidos/Rifas/Bilhetes) =====
JAZZMIN_SETTINGS = {
    # Branding
    "site_title": "PSS - Administração",
    "site_header": "Painel de Controle",
    "site_brand": "PAINEL DE CONTROLE",
    "welcome_sign": "Bem-vindo",
    "site_logo": "img/logoapp.png",
    "site_icon": "img/logoapp.ico",
    "copyright": "Porto Seguro da Sorte",

    # Menus Superiores
    "topmenu_links": [
        {"name": "Início", "url": "admin:index", "permissions": ["auth.view_user"]},

        {
            "name": "Dashboard",
            "url": "app_dashboard:dash1",
            "icon": "fas fa-chart-line",
            "new_tab": False,
        },

        #{"name": "Dash2", "url": "app_dashboard:dash2", "icon": "fas fa-chart-line", "target_blank": False},

        {"name": "Suporte", "url": "admin_suporte", "new_tab": False},
        {"name": "Documentação Técnica",
        "url": "/api/v1/swagger/",
        "icon": "fas fa-book",
        "target_blank": True,
        "permissions": ["app_users.view_technicaldocs"],
        },
    ],

    # Menu do Usuário
    "usermenu_links": [
        {"name": "Painel Principal", "url": "admin:index", "icon": "fas fa-home"},
        {"name": "Dashboard", "url": "app_dashboard:dash1", "icon": "fas fa-chart-line"},
        #{"name": "Dashboard2", "url": "app_dashboard:dash2", "icon": "fas fa-chart-line"},

        # Exemplos comentados (manter conforme sua necessidade)
        # {"model": "auth.user"},
        # {"model": "auth.group"},
        # {"name": "Minha Conta", "url": "admin:password_change", "icon": "fas fa-user-cog"},
        # {"name": "Alterar Senha", "url": "admin:password_change", "icon": "fas fa-key"},
        # {"name": "Sair", "url": "admin:logout", "icon": "fas fa-sign-out-alt"},
    ],

    # Sidebar e Navegação
    "show_sidebar": True,
    "navigation_expanded": True,
    #"hide_apps": ["django.contrib.admin", "app_users",],
    
    "hide_models": [
        "token_blacklist.OutstandingToken",  # Oculta Tokens Pendentes (Tokens não utilizados)
        "token_blacklist.BlacklistedToken",  # Oculta Tokens na Lista Negra
    ],
    "order_with_respect_to": ["admin:index", "app_dashboard", "app_company", "auth", "app_users"],

    # Ícones (CORRIGIDOS)
    "icons": {

        "token_blacklist.OutstandingToken": "fas fa-hourglass-half",
        "token_blacklist.BlacklistedToken": "fas fa-times-circle",

        "app_users.HistoricalUserProfile": "fas fa-user-clock",
        "app_users.HistoricalCustomUser": "fas fa-user-clock",

        "app_company.HistoricalCompany": "fas fa-building",
        "app_orders.HistoricalOrder": "fas fa-box",
        "app_raffles.HistoricalRaffle": "fas fa-trophy",
        "app_tickets.HistoricalTicket": "fas fa-ticket-alt",

        "app_company": "fas fa-building",
        "app_company.Company": "fas fa-building",
        "auth": "fas fa-users-cog",
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users",
        "app_dashboard": "fas fa-chart-line",
        "app_users.CustomUser": "fas fa-user-circle",

        "app_raffles": "fas fa-trophy",
        "app_raffles.Raffle": "fas fa-ticket-alt",
        "app_tickets": "fas fa-receipt",
        "app_tickets.Ticket": "fas fa-receipt",
        "app_orders.Order": "fas fa-box-open",
        "app_orders.Payment": "fas fa-credit-card",
        "app_orders.OrderPayment": "fas fa-credit-card",
        "app_pagarme.Transaction": "fas fa-credit-card",
    },

    # LISTA DE APLICATIVOS E MODELOS PARA AGRUPAMENTO (SOLUÇÃO REVISADA E OTIMIZADA)
    "app_list": [
        {
            "name": "Painel Principal",
            "url": "admin:index",
            "icon": "fas fa-home",
            "models": ["admin:index"]
        },
        
        # 2. Dashboard
        "app_dashboard",
        
        # 3. Autenticação e Usuários
        {
            "name": "Autenticação e Autorização",
            "icon": "fas fa-user-shield",
            "models": [
                "auth.User",
                "auth.Group",
                "app_users.CustomUser",
            ]
        },
        
        # 4. GRUPO: Gestão da Empresa
        {
            "name": "Gestão da Empresa",
            "icon": "fas fa-building",
            "models": [
                "app_company.Company",
            ]
        },

        # 5. GRUPO: Gestão de Rifas (CORRIGIDO)
        {
            "name": "Gestão de Rifas",
            "icon": "fas fa-trophy",
            "models": [
                "app_raffles.Raffle",       # <-- CORRIGIDO: de 'Rifa' para 'Raffle'
                "app_tickets.Ticket",       # <-- CORRIGIDO: de 'Bilhete' para 'Ticket'
            ]
        },
        
        # 6. GRUPO: Gestão de Pedidos (CORRIGIDO)
        {
            "name": "Gestão de Pedidos",
            "icon": "fas fa-box",
            "models": [
                "app_orders.Order",         # <-- CORRIGIDO: de 'Pedido' para 'Order'
            ]
        },
        
        # 7. Utilitários (Apps restantes que podem ter modelos no admin)
        "app_core", 
        "app_auth",

        # 8. Auditoria
        {
            "name": "Auditoria",
            "icon": "fas fa-clipboard-check",
            "models": [
                "app_users.HistoricalUserProfile",
                "app_users.HistoricalCustomUser",
                "app_company.HistoricalCompany",
                "app_orders.HistoricalOrder",
                "app_orders.HistoricalOrderPayment",
                "app_raffles.HistoricalRaffle",
                "app_tickets.HistoricalTicket",
            ],
        },
    ],

    # UI / UX
    "language_chooser": True,   # IMPORTANTE: Evita erro 500 (NoReverseMatch)
    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "related_modal_active": True,
    "use_google_fonts_cdn": True,
    "show_ui_builder": False,

    # User Avatar (Defina como None ou um campo do model User ex: 'avatar')
    "user_avatar": "api/v1/avatar/me/",
    #"user_avatar": "none",

    # Layout dos Formulários
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "auth.user": "horizontal_tabs",
        "auth.group": "horizontal_tabs",
    },

    "custom_css": "css/jazzmin_custom.css, css/jazzmin_login.css, css/custom_fonts.css",
    "custom_js": "js/sidebar.js",
}

JAZZMIN_UI_TWEAKS = {
    # Temas sugeridos (comente/descomente conforme necessidade)
    # "show_ui_builder": True,
    # "theme": "flatly",
    # "theme": "cosmo",
    # "theme": "darkly",

    "layout": "sidebar-mini",
    "layout_boxed": False,
    "navbar": "navbar-dark",
    "navbar_fixed": True,
    "navbar_small_text": False,
    "no_navbar_border": True,
    "sidebar": "sidebar-dark-primary",
    "sidebar_fixed": True,
    "sidebar_nav_small_text": True,
    "sidebar_disable_expand": True,
    "sidebar_nav_child_indent": True,
    "sidebar_nav_compact_style": True,
    "sidebar_nav_legacy_style": True,
    "sidebar_nav_flat_style": True,
    "body_small_text": False,
    "brand_small_text": True,
    "brand_colour": False,
    "accent": "accent-primary",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success",
    },
    "footer_fixed": True,
    "footer_small_text": True,
    "actions_sticky_top": False,
    "dark_mode_theme": None,
}

# ===== 13. DRF / Swagger / API =====
REST_FRAMEWORK = {
    "DATETIME_FORMAT": "%d/%m/%Y %H:%M",
    "DATE_FORMAT": "%d/%m/%Y",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,    
    # Forçar autenticação composta globalmente: Session (sem CSRF) + JWT.
    # Isso garante que requisições sem credenciais recebam 401 (e não 403).
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "app_auth.auth.CompositeAuthentication",
    ],
    # Mantemos a política de permissões padrão (ajuste se desejar)
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "EXCEPTION_HANDLER": "app_core.errors.custom_exception_handler",
}

SWAGGER_SETTINGS = {
    "USE_SESSION_AUTH": True,
    "LOGIN_URL": "/admin/login/",
    "LOGOUT_URL": "/admin/logout/",
    "VALIDATOR_URL": None,
    "SECURITY_DEFINITIONS": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "JWT token. Formato: Bearer <token>",
        },
    },
    "SECURITY_REQUIREMENTS": [{"Bearer": []}],
    "TAGS": [
        {"name": "Autenticação", "description": "Endpoints de login, logout e geração de tokens JWT."},
        {"name": "Usuários", "description": "Endpoints para manipulação de usuários."},
        {"name": "Grupos", "description": "Endpoints de gerenciamento de permissões."},
        {"name": "Empresas", "description": "Rotas relacionadas a EMPRESA USUÁRIA."},
        {"name": "Rifas", "description": "Rotas relacionadas a rifas."},
        {"name": "Bilhetes", "description": "Rotas relacionadas a bilhetes."},
        {"name": "Pedidos", "description": "Os pedidos que agrupa os bilhetes comprados e vincula ao pagamento."},
    ],
}

# ===== 13.1 Simple JWT =====
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=7),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=14),
    "ROTATE_REFRESH_TOKENS": False,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# ===== 14. Auth / Login / URLs =====
LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/admin/app_dashboard/dash1/"
LOGOUT_REDIRECT_URL = "/admin/login/"
PLATFORM_URL = os.getenv("PLATFORM_URL", "/r/slug_da_rifa?seller_reference")
DASHBOARD_URL = os.getenv("DASHBOARD_URL", "/r/slug_da_rifa?seller_reference")

# ===== 15. Email =====
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", os.getenv("EMAIL_HOST_USER", "mmstec@gmail.com"))
EMAIL_SUBJECT_PREFIX = os.getenv("EMAIL_SUBJECT_PREFIX", "[PSS] ")
SERVER_EMAIL = os.getenv("SERVER_EMAIL", DEFAULT_FROM_EMAIL)
SUPPORT_EMAIL = os.getenv("SUPPORT_EMAIL", "mmstec@gmail.com")

EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "3600"))

# ===== 16. CORS & Session =====
CORS_ALLOWED_ORIGINS = split_csv(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://127.0.0.1:5173,https://meu-dominio.com"
)
CORS_ALLOW_CREDENTIALS = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_AGE = 30 * 60  # 30 minutos
SESSION_SAVE_EVERY_REQUEST = True
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

CSRF_COOKIE_SAMESITE = os.getenv("CSRF_COOKIE_SAMESITE", "Lax")
SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")

# ===== 17. Segurança (Produção) =====
# Proxy SSL Header (para Nginx/Cloudflare)
if env_bool("USE_PROXY_SSL_HEADER", False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    USE_X_FORWARDED_HOST = True

if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", True)
    CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", True)
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
    SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", True)
    SECURE_REFERRER_POLICY = os.getenv("SECURE_REFERRER_POLICY", "same-origin")
    X_FRAME_OPTIONS = os.getenv("X_FRAME_OPTIONS", "DENY")