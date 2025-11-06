# pss/settings.py
from pathlib import Path
import os
from dotenv import load_dotenv

# ===== Caminhos / .env =====
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# ===== Segurança / Debug =====
def env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name, str(default))
    return str(val).strip().lower() in {"1", "true", "t", "yes", "y", "on"}

SECRET_KEY = os.getenv("SECRET_KEY", "unsafe_dev_key")
DEBUG = env_bool("DEBUG", True)

# Aceita múltiplos hosts separados por vírgula — em DEV pode usar "*"
ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "*").split(",") if h.strip()]

# Em produção, **configure** CSRF_TRUSTED_ORIGINS com origem/scheme
_csrf = os.getenv("CSRF_TRUSTED_ORIGINS", "")
CSRF_TRUSTED_ORIGINS = [o.strip() for o in _csrf.split(",") if o.strip()]

# ===== Apps =====
INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # 3rd-party
    "rest_framework",
    "corsheaders",
    "drf_yasg",

    # Domínio
    "app_raffles",
]

# ===== Middleware =====
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "pss.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "pss.wsgi.application"

# ===== Banco (PostgreSQL) =====
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME"),
        "USER": os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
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

# ===== Arquivos estáticos =====
# Em DEV (DEBUG=True), runserver serve STATIC_URL automaticamente
STATIC_URL = "/static/"

# Onde ficam seus assets locais (css, img, js) durante desenvolvimento
STATICFILES_DIRS = [BASE_DIR / "static"]

# Pasta de coletados para produção (collectstatic)
STATIC_ROOT = BASE_DIR / "staticfiles"

# ===== DRF =====
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
}

# ===== Swagger (drf-yasg) =====
# Observação: a proteção por sessão é feita nas urls via permission_classes=IsAuthenticated.
SWAGGER_SETTINGS = {
    "USE_SESSION_AUTH": True,
    "LOGIN_URL": "/admin/login/",
    "LOGOUT_URL": "/admin/logout/",
    "VALIDATOR_URL": None,
}

# ===== Auth / Login =====
LOGIN_URL = "/admin/login/"
LOGIN_REDIRECT_URL = "/admin/"
LOGOUT_REDIRECT_URL = "/admin/login/"

# ===== Email (DEV: console | PROD: Gmail SMTP via .env) =====
# Em desenvolvimento, padrão é console (não envia e-mail real).
# Em produção (DEBUG=False), usa SMTP conforme variáveis do .env.
if DEBUG:
    EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
else:
    EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
    EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
    EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")  # seuemail@gmail.com
    EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")  # App Password (16 chars)
    EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
    EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", False)

# Remetente padrão (usa o do .env; se não houver, cai para o user do SMTP)
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", os.getenv("EMAIL_HOST_USER", "no-reply@pss.local"))
EMAIL_SUBJECT_PREFIX = os.getenv("EMAIL_SUBJECT_PREFIX", "[PSS] ")

# E-mails de erro do Django (opcional)
SERVER_EMAIL = os.getenv("SERVER_EMAIL", DEFAULT_FROM_EMAIL)
# ADMINS = [("Seu Nome", "seuemail@gmail.com")]

# Tempo de validade do link de reset (padrão 1h). Pode ajustar via .env.
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "3600"))

# ===== CORS =====
CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]

# ===== Chave primária padrão =====
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ===== Sessão: expira após 30 minutos de inatividade =====
SESSION_COOKIE_AGE = 30 * 60          # 1800 segundos
SESSION_SAVE_EVERY_REQUEST = True     # renova a cada request
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# ===== Jazzmin (branding) =====
JAZZMIN_SETTINGS = {
    "site_title": "Porto Seguro da Sorte",
    "site_header": "Porto Seguro da Sorte",
    "site_brand": "PSS",
    "welcome_sign": "Bem-vindo",

    # Coloque os arquivos em /static/img/
    "site_logo": "img/logopss.png",
    "site_icon": "img/logopss.ico",

    "topmenu_links": [
        {"name": "Início", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "Swagger", "url": "/api/v1/swagger/"},
    ],

    "show_sidebar": True,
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
    },

    "hide_apps": [],
    "hide_models": [],
    "use_google_fonts_cdn": True,
}

# ===== Jazzmin UI (aponta pro SEU login.css em /static/css) =====
JAZZMIN_UI_TWEAKS = {
    "custom_css": "css/login.css",
    "theme": "flatly",
    "layout": "sidebar-mini",
    "layout_boxed": False,

    # Navbar
    "navbar": "navbar-dark",
    "navbar_fixed": True,
    "navbar_small_text": False,
    "no_navbar_border": True,

    # Sidebar
    "sidebar": "sidebar-dark-primary",
    "sidebar_fixed": True,
    "sidebar_nav_small_text": True,
    "sidebar_disable_expand": True,
    "sidebar_nav_child_indent": True,
    "sidebar_nav_compact_style": True,
    "sidebar_nav_legacy_style": True,
    "sidebar_nav_flat_style": True,

    # Texto
    "body_small_text": False,
    "brand_small_text": True,

    # Acentos e botões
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

    # Rodapé e ações
    "footer_fixed": True,
    "footer_small_text": True,
    "actions_sticky_top": False,

    # Tema escuro opcional
    "dark_mode_theme": None,

    "use_google_fonts_cdn": True,
}

# ===== Reforços de segurança automáticos quando DEBUG=False =====
if not DEBUG:
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", True)
    CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", True)
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))  # 1 ano
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", True)
    SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", True)
    SECURE_REFERRER_POLICY = os.getenv("SECURE_REFERRER_POLICY", "same-origin")
    X_FRAME_OPTIONS = os.getenv("X_FRAME_OPTIONS", "DENY")
