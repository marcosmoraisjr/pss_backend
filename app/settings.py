# app/settings.py
import os
from pathlib import Path
from dotenv import load_dotenv
from urllib.parse import urlparse, parse_qsl

load_dotenv()

# ===== Caminhos / .env =====
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# ===== Helpers =====
def env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name, str(default))
    return str(val).strip().lower() in {"1", "true", "t", "yes", "y", "on"}

def split_csv(name: str, default: str = ""):
    raw = os.getenv(name, default)
    return [x.strip() for x in raw.split(",") if x.strip()]

# ===== Segurança / Debug =====
SECRET_KEY = os.getenv("SECRET_KEY", "unsafe_dev_key")
DEBUG = env_bool("DEBUG", True)

# Hosts
#ALLOWED_HOSTS = split_csv("ALLOWED_HOSTS", "*")
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS","127.0.0.1,.vercel.app").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [f"https://{d.strip()}" if not d.startswith("https://") else d.strip()
                        for d in os.getenv("CSRF_TRUSTED_ORIGINS","https://*.vercel.app").split(",") if d.strip()]

# CSRF Trusted Origins (com esquema obrigatório em Django 4+)
_csrf = os.getenv("CSRF_TRUSTED_ORIGINS", "")
CSRF_TRUSTED_ORIGINS = split_csv("CSRF_TRUSTED_ORIGINS", _csrf)

# Fallback amigável em DEV se não vier nada e estiver com DEBUG=True
if DEBUG and not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]

# ===== Apps =====
INSTALLED_APPS = [
    # tema...
    "jazzmin",

    # apps Django...
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
      
    # bibliotecas
    "rest_framework",       # APIs REST/CRUD
    "corsheaders",          # CORS para APIs permite Frontend React consumir API
    "drf_yasg",             # Endpoint /swagger/ mostrando rotas

    # apps de domínio (uso prefixo app_)
    'app_dashboard',        #metricas e gráficos
    "app_core",             #configs gerais
    "app_raffles",          #lógica de rifas
    
    # 🔑 CHAVE: MOVER app_users PARA O FINAL
    'app_users.apps.AppUsersConfig',       # tudo sobre usuários
]

# ===== Middleware =====
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # <== logo após SecurityMiddleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "app.urls"

# ===== Templates =====
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # templates/admin/login.html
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
# Replace the DATABASES section of your settings.py with this
tmpPostgres = urlparse(os.getenv("DATABASE_URL"))
# Add these at the top of your settings.py
import os
from dotenv import load_dotenv
from urllib.parse import urlparse, parse_qsl

load_dotenv()

# Replace the DATABASES section of your settings.py with this
from urllib.parse import urlparse, parse_qsl  # mantém suas imports locais

def _as_str(v):
    if isinstance(v, (bytes, bytearray)):
        return v.decode()
    return v

tmpPostgres = urlparse(os.getenv("DATABASE_URL", ""))

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        #"NAME": _as_str(tmpPostgres.path).replace("/", ""),  # <- aqui era o crash
        'NAME': (tmpPostgres.path.decode() if isinstance(tmpPostgres.path, (bytes, bytearray)) else tmpPostgres.path).lstrip('/'),
        "USER": _as_str(tmpPostgres.username) or "",
        "PASSWORD": _as_str(tmpPostgres.password) or "",
        "HOST": _as_str(tmpPostgres.hostname) or "",
        "PORT": str(tmpPostgres.port) if tmpPostgres.port else "",
        "OPTIONS": dict(parse_qsl(_as_str(tmpPostgres.query) or "")),
    }
}

# ===== Validação de senha =====
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ===== i18n / TZ =====

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Bahia"
USE_I18N = True
USE_TZ = True
USE_L10N = False

# Formato de data/hora padrão
DATE_FORMAT = "d/m/Y"
DATETIME_FORMAT = "d/m/Y H:i"

# ===== Arquivos estáticos =====
STATIC_URL = "/static/"

# Evita erro em produção se a pasta local 'static/' não existir
_static_dir = BASE_DIR / "static"
if _static_dir.exists():
    STATICFILES_DIRS = [_static_dir]
else:
    STATICFILES_DIRS = []

STATIC_ROOT = BASE_DIR / "staticfiles"

# ===== DRF =====
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
}

# ===== Swagger (drf-yasg) =====
SWAGGER_SETTINGS = {
    "USE_SESSION_AUTH": True,
    "LOGIN_URL": "/admin/login/",
    "LOGOUT_URL": "/admin/logout/",
    "VALIDATOR_URL": None,
    "TAGS": [
        {"name": "Usuários", "description": "Endpoints para manipulação de usuários e avatares."},
        {"name": "Grupos", "description": "Endpoints de gerenciamento de permissões (Grupos)."},
        {"name": "Rifas", "description": "Rotas relacionadas a rifas."},
        {"name": "Bilhetes", "description": "Rotas relacionadas a bilhetes."}
    ]
}

# ===== Auth / Login =====
LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/admin/dashboard/"
LOGOUT_REDIRECT_URL = "/admin/login/"

# ===== Email (DEV: console | PROD: SMTP via .env) =====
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
# ===== Redefinição de senha =====

PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "3600"))

# ===== CORS =====
CORS_ALLOWED_ORIGINS = split_csv("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
CORS_ALLOW_CREDENTIALS = True  # Permite cookies/sessões em chamadas do front

# ===== Chave primária padrão =====
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ===== Sessão: expira após 30 minutos de inatividade =====
SESSION_COOKIE_AGE = 30 * 60          # 1800 segundos
SESSION_SAVE_EVERY_REQUEST = True     # renova a cada request
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# ===== Cookies (compatibilidade) =====
CSRF_COOKIE_SAMESITE = os.getenv("CSRF_COOKIE_SAMESITE", "Lax")
SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")

# ===== URLs base da plataforma =====
PLATFORM_URL = os.getenv("PLATFORM_URL", "https://portosegurodasorte.com.br")
DASHBOARD_URL = os.getenv("DASHBOARD_URL", "https://admin.portosegurodasorte.com.br")

# ===== Jazzmin (branding) =====
JAZZMIN_SETTINGS = {
    "custom_css": "css/jazzmin_custom.css, css/jazzmin_login.css",
    "custom_js": "js/sidebar.js",
    "user_avatar": "api/v1/avatar/me/", 
    "site_header": "Painel de Controle", # Altera o texto principal acima do "marcosmorais"
    "site_title": "PSS - Administração", # Altera o texto na aba do navegador
    "site_brand": "PAINEL DE CONTROLE",
    "welcome_sign": "Bem-vindo",
    "site_logo": "img/logoapp.png",
    "site_icon": "img/logoapp.ico",
    "index_title": "Iníciooooo",   # Muda o texto do Dashboard
    "topmenu_links": [
        {"name": "Início", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "Dashboard", "url": "/admin/dashboard/", "new_tab": False},
        {"name": "Contato", "url": "/admin/contato/", "new_tab": False},
        {"name": "Documentação Técnica", "url": "/api/v1/swagger/"},
    ],
    "usermenu_links": [],
    #"usermenu_links": [
    #    # 1. Minha Conta (sobrescreve o "Account" e aponta para Alterar Senha)
    #    {"name": "Minha Conta", "url": "admin:password_change", "icon": "fas fa-user-cog"},
    #    # 2. Meu Painel
    #    {"name": "Meu Painel", "url": "admin:index", "icon": "fas fa-home"},
    #    # 3. Alterar Senha
    #    {"name": "Alterar Senha", "url": "admin:password_change", "icon": "fas fa-key"},
    #    # 4. Encerrar Sessão
    #    {"name": "Sair", "url": "admin:logout", "icon": "fas fa-sign-out-alt"},
    #],
     # Outra forma: Influenciar o menu lateral com order_with_respect_to
    "order_with_respect_to": ["admin:index", "auth", "rifas"],
    "show_sidebar": True,
    "show_sidebar_user_panel": True, 
    "navigation_expanded": True,
    "changeform_format": "horizontal_tabs",
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users",
        "app_raffles.Lottery": "fas fa-trophy",
        "app_raffles.Raffle": "fas fa-ticket-alt",
        "app_raffles.RaffleNumber": "far fa-list-alt",
        "app_raffles.Order": "fas fa-shopping-cart",
        "app_raffles.OrderItem": "fas fa-list",
        "app_raffles.Payment": "fas fa-credit-card",
        "app_raffles.RaffleSellerLink": "fas fa-link",
        "app_dashboard": "fas fa-chart-line",

    },
    # apps que você quer esconder
    "hide_apps": ["django.contrib.admin"],
    "hide_models": [],
    "use_google_fonts_cdn": True,
}

# ===== Jazzmin UI =====
JAZZMIN_UI_TWEAKS = {
    
    "theme": "flatly",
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
    "use_google_fonts_cdn": True,
}

# ===== Proxy/TLS (evita loop e detecta https atrás de Nginx/Cloudflare) =====
# Ative via .env definindo USE_PROXY_SSL_HEADER=True quando houver proxy terminando TLS
if env_bool("USE_PROXY_SSL_HEADER", False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    USE_X_FORWARDED_HOST = True

# ===== Reforços de segurança quando DEBUG=False (100% controlados por .env) =====
if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", True)
    CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", True)
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))  # 1 ano
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
    SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", True)
    SECURE_REFERRER_POLICY = os.getenv("SECURE_REFERRER_POLICY", "same-origin")
    X_FRAME_OPTIONS = os.getenv("X_FRAME_OPTIONS", "DENY")
