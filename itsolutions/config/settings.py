"""
Django settings for the IT Solutions site (marketing + inventory).
"""
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-insecure-change-me-in-production")

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"
# Never run the live site (Vercel) with DEBUG on: its error pages expose
# settings and request details. Local development keeps the default above.
if os.environ.get("VERCEL"):
    DEBUG = False

# Get allowed hosts from environment or default to localhost and Vercel domains
allowed_hosts_env = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,jabemsolutions.vercel.app,jabemsolutions-9m6egd5ej-moneybotsafrica-blip.vercel.app,jabeesolutions.vercel.app,https://jabemsolutions.vercel.app")
ALLOWED_HOSTS = allowed_hosts_env.split(",")

# Custom production domain on/off switch.
# Off (the default) takes jabemsolutions.co.ke offline: Django answers
# "Bad Request (400)" for it, while the *.vercel.app addresses keep working.
# To bring the domain back, change the default below to "True" (or set the
# CUSTOM_DOMAIN_ONLINE=True environment variable in Vercel) and redeploy.
CUSTOM_DOMAINS = ("jabemsolutions.co.ke", "www.jabemsolutions.co.ke")
CUSTOM_DOMAIN_ONLINE = os.environ.get("CUSTOM_DOMAIN_ONLINE", "False") == "True"
if CUSTOM_DOMAIN_ONLINE:
    for _domain in CUSTOM_DOMAINS:
        if _domain not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(_domain)

# For Vercel deployment, add dynamic Vercel domains
if os.environ.get("VERCEL"):
    # Add the current Vercel deployment URL
    vercel_url = os.environ.get("VERCEL_URL", "")
    if vercel_url:
        ALLOWED_HOSTS.append(vercel_url)
        # Add with .vercel.app suffix if not already present
        if not vercel_url.endswith(".vercel.app"):
            ALLOWED_HOSTS.append(f"{vercel_url}.vercel.app")
    
    # Always add the main production domains
    if "jabemsolutions.vercel.app" not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append("jabemsolutions.vercel.app")
    if "jabeesolutions.vercel.app" not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append("jabeesolutions.vercel.app")
    if "https://jabemsolutions.vercel.app" not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append("https://jabemsolutions.vercel.app")

# Remove duplicates and empty strings
ALLOWED_HOSTS = list(set([host for host in ALLOWED_HOSTS if host]))

# While the domain is switched off, strip it even if DJANGO_ALLOWED_HOSTS lists it.
if not CUSTOM_DOMAIN_ONLINE:
    ALLOWED_HOSTS = [h for h in ALLOWED_HOSTS if h.lstrip(".") not in CUSTOM_DOMAINS]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "storages",

    # local apps
    "accounts",
    "core",
    "catalog",
]

MIDDLEWARE = [
    # First, so a switched-off custom domain gets a plain offline page
    # instead of a DisallowedHost error (see CUSTOM_DOMAIN_ONLINE above).
    "core.middleware.DomainOfflineMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# WhiteNoise configuration
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_URL = "/static/"

ROOT_URLCONF = "config.urls"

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
                "core.context_processors.site_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASE_URL = os.environ.get("DATABASE_URL")
if DATABASE_URL:
    import dj_database_url
    # Serverless functions must not retain database sessions between requests.
    # Supabase's session pool has a small connection limit, and persistent
    # connections from multiple Vercel instances quickly exhaust it.
    database_conn_max_age = 0 if os.environ.get("VERCEL") else 600
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=database_conn_max_age,
            conn_health_checks=bool(os.environ.get("VERCEL")),
        )
    }
    if os.environ.get("VERCEL"):
        # Safe when DATABASE_URL is switched to Supabase's transaction pooler.
        DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True

# Static files are configured above with WhiteNoise
STATICFILES_DIRS = [BASE_DIR / "static"]
# With hashed static names (DEBUG off), a file missing from the manifest falls
# back to its plain URL instead of raising a server error.
WHITENOISE_MANIFEST_STRICT = False

# Configure storage backend
if DEBUG:
    # Local filesystem storage for development
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }
    MEDIA_URL = "/media/"
    MEDIA_ROOT = BASE_DIR / "media"
else:
    # Vercel functions have an ephemeral filesystem. Uploaded media must use
    # external object storage; bundled static assets are served by WhiteNoise.
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }
    MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME", "wv4vftnd")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "core:home"
LOGOUT_REDIRECT_URL = "core:home"

# Email — Zoho Mail SMTP (https://help.zoho.com imap.zoho.com / smtp.zoho.com).
# Set ZOHO_EMAIL_USER + ZOHO_EMAIL_PASSWORD (app-specific password) in the
# environment; without them Django falls back to the console backend (dev).
ZOHO_EMAIL_USER = os.environ.get("ZOHO_EMAIL_USER", "sales@jabemsolutions.co.ke")
ZOHO_EMAIL_PASSWORD = os.environ.get("ZOHO_EMAIL_PASSWORD", "")
if ZOHO_EMAIL_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = "smtp.zoho.com"
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "465"))
    if EMAIL_PORT == 465:
        EMAIL_USE_SSL = True
    else:  # 587
        EMAIL_USE_TLS = True
    EMAIL_HOST_USER = ZOHO_EMAIL_USER
    EMAIL_HOST_PASSWORD = ZOHO_EMAIL_PASSWORD
    EMAIL_TIMEOUT = 30
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = ZOHO_EMAIL_USER
SERVER_EMAIL = ZOHO_EMAIL_USER

SITE_NAME = "Jabem Solutions Ltd"
COMPANY_PHONE = ""
COMPANY_EMAIL = "sales@jabemsolutions.co.ke"
COMPANY_ADDRESS = "Nairobi, Kenya"
COMPANY_WHATSAPP = "+254736794594"

# Canonical public origin used for SEO (canonical links, sitemap, structured
# data) so preview hosts like *.vercel.app don't compete with the real domain.
SITE_URL = os.environ.get("SITE_URL", "https://jabemsolutions.co.ke").rstrip("/")
# Token from Google Search Console's "HTML tag" verification method.
GOOGLE_SITE_VERIFICATION = os.environ.get(
    "GOOGLE_SITE_VERIFICATION", "iQ4CHexiBQUUhC4nVi_UlkVJNma_kziQk6EBXYeshHo"
)

# Production hardening — only applied when DEBUG is off, so local dev over
# plain http keeps working without extra setup.
if not DEBUG:
    # Vercel terminates HTTPS and forwards requests over HTTP with this header;
    # without it the HTTPS redirect below would loop forever.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SECURE_SSL_REDIRECT", "True") == "True"
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 7
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    csrf_origins = os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "")
    CSRF_TRUSTED_ORIGINS = [o for o in csrf_origins.split(",") if o]
