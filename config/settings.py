
"""
Django settings for Loreto One.

Development:
    SQLite + local file storage.

Production:
    PostgreSQL + HTTPS.
    Local file storage for initial Essential deployment.
    Cloudflare R2 can be enabled later through environment variables.
"""

from pathlib import Path
import os
import dj_database_url


# ============================================================
# RUTAS DEL PROYECTO
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================
# ENTORNO
# ============================================================

IS_PRODUCTION = (
    os.environ.get("RENDER", "").lower() == "true"
    or os.environ.get("DJANGO_ENV", "").lower() == "production"
)


# ============================================================
# SEGURIDAD PRINCIPAL
# ============================================================

SECRET_KEY = os.environ.get("SECRET_KEY")

if not SECRET_KEY:
    if IS_PRODUCTION:
        raise RuntimeError(
            "ERROR: SECRET_KEY no configurada en producción."
        )

    SECRET_KEY = (
        "django-insecure-local-development-only-"
        "loreto-one-do-not-use-in-production"
    )

DEBUG = not IS_PRODUCTION


# ============================================================
# HOSTS AUTORIZADOS
# ============================================================

if IS_PRODUCTION:
    ALLOWED_HOSTS = []
else:
    ALLOWED_HOSTS = [
        "localhost",
        "127.0.0.1",
    ]

ALLOWED_HOSTS += [
    host.strip()
    for host in os.environ.get(
        "ALLOWED_HOSTS", ""
    ).split(",")
    if host.strip()
]

RENDER_EXTERNAL_HOSTNAME = os.environ.get(
    "RENDER_EXTERNAL_HOSTNAME"
)

if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

ALLOWED_HOSTS = list(dict.fromkeys(ALLOWED_HOSTS))

if IS_PRODUCTION and not ALLOWED_HOSTS:
    raise RuntimeError(
        "ERROR: Configura ALLOWED_HOSTS en producción."
    )


# ============================================================
# HTTPS / CSRF
# ============================================================

CSRF_TRUSTED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.environ.get(
        "CSRF_TRUSTED_ORIGINS", ""
    ).split(",")
    if origin.strip()
]

if RENDER_EXTERNAL_HOSTNAME:
    CSRF_TRUSTED_ORIGINS.append(
        f"https://{RENDER_EXTERNAL_HOSTNAME}"
    )

if IS_PRODUCTION:
    for host in ALLOWED_HOSTS:
        if host not in ("localhost", "127.0.0.1"):
            origin = f"https://{host}"
            if origin not in CSRF_TRUSTED_ORIGINS:
                CSRF_TRUSTED_ORIGINS.append(origin)

SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

SECURE_SSL_REDIRECT = IS_PRODUCTION

# Activar HSTS después de verificar HTTPS y el dominio.
SECURE_HSTS_SECONDS = 0

SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

SESSION_COOKIE_SECURE = IS_PRODUCTION
CSRF_COOKIE_SECURE = IS_PRODUCTION

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False

SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

X_FRAME_OPTIONS = "DENY"


# ============================================================
# APLICACIONES
# ============================================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Almacenamiento compatible con S3 / Cloudflare R2.
    "storages",

    # Aplicaciones de Loreto One.
    "core",
    "pacientes",
    "recepcion",
    "api",
]


# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",

    "whitenoise.middleware.WhiteNoiseMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ============================================================
# URLS
# ============================================================

ROOT_URLCONF = "config.urls"


# ============================================================
# AUTENTICACIÓN
# ============================================================

LOGIN_URL = "/login/"


# ============================================================
# TEMPLATES
# ============================================================

TEMPLATES = [
    {
        "BACKEND": (
            "django.template.backends.django.DjangoTemplates"
        ),

        "DIRS": [],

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


# ============================================================
# WSGI
# ============================================================

WSGI_APPLICATION = "config.wsgi.application"


# ============================================================
# BASE DE DATOS
# ============================================================

DATABASE_URL = os.environ.get("DATABASE_URL")

if IS_PRODUCTION and not DATABASE_URL:
    raise RuntimeError(
        "ERROR: DATABASE_URL no configurada. "
        "Producción requiere PostgreSQL."
    )

if IS_PRODUCTION:
    DATABASES = {
        "default": dj_database_url.config(
            conn_max_age=600,
            conn_health_checks=True,
            ssl_require=True,
        )
    }
else:
    DATABASES = {
        "default": dj_database_url.config(
            default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
            conn_max_age=600,
            conn_health_checks=True,
        )
    }


# ============================================================
# VALIDACIÓN DE CONTRASEÑAS
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# ============================================================
# INTERNACIONALIZACIÓN
# ============================================================

LANGUAGE_CODE = "es-mx"

TIME_ZONE = "America/Mexico_City"

USE_I18N = True

USE_TZ = True


# ============================================================
# ARCHIVOS ESTÁTICOS
# ============================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES_STATIC = {
    "BACKEND": (
        "whitenoise.storage."
        "CompressedManifestStaticFilesStorage"
    ),
}


# ============================================================
# ALMACENAMIENTO DE ARCHIVOS
# ============================================================

# R2 es opcional en esta etapa.
# Essential utiliza almacenamiento local inicialmente.
# No habilitar adjuntos clínicos hasta tener almacenamiento
# persistente y respaldos configurados.

R2_ACCESS_KEY = os.environ.get("AWS_ACCESS_KEY_ID")
R2_SECRET_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
R2_BUCKET = os.environ.get("AWS_STORAGE_BUCKET_NAME")
R2_ENDPOINT = os.environ.get("AWS_S3_ENDPOINT_URL")

if all([
    R2_ACCESS_KEY,
    R2_SECRET_KEY,
    R2_BUCKET,
    R2_ENDPOINT,
]):
    DEFAULT_FILE_STORAGE = (
        "storages.backends.s3.S3Storage"
    )

    STORAGES_DEFAULT = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "access_key": R2_ACCESS_KEY,
            "secret_key": R2_SECRET_KEY,
            "bucket_name": R2_BUCKET,
            "endpoint_url": R2_ENDPOINT,
            "region_name": os.environ.get(
                "AWS_S3_REGION_NAME",
                "auto",
            ),
            "addressing_style": os.environ.get(
                "AWS_S3_ADDRESSING_STYLE",
                "path",
            ),
            "querystring_auth": True,
            "querystring_expire": 900,
            "default_acl": None,
            "file_overwrite": False,
        },
    }
else:
    STORAGES_DEFAULT = {
        "BACKEND": (
            "django.core.files.storage.FileSystemStorage"
        ),
    }

STORAGES = {
    "default": STORAGES_DEFAULT,
    "staticfiles": STORAGES_STATIC,
}


# ============================================================
# REGISTRO DE ERRORES
# ============================================================

LOGGING = {
    "version": 1,

    "disable_existing_loggers": False,

    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "ERROR",
        },
    },

    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}


# ============================================================
# CONFIGURACIÓN GENERAL
# ============================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
