"""Base Django settings for innos-admin project."""
from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(env_file=str(BASE_DIR / ".env"))

SECRET_KEY = env("SECRET_KEY", default="django-insecure-change-me-in-production")

DEBUG = False

ALLOWED_HOSTS = []

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "apps.accounts",
    "apps.emails",
    "apps.jobs",
    "apps.mailer",
    "apps.resumes",
    "apps.datasync",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "innos_admin.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "innos_admin.wsgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "accounts:login"

CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

GROQ_API_KEY = env("GROQ_API_KEY", default="")
GROQ_MODEL = env("GROQ_MODEL", default="llama-3.1-8b-instant")

EMAIL_IMAP_SERVER = env("EMAIL_IMAP_SERVER", default="imap.gmail.com")
EMAIL_IMAP_PORT = env.int("EMAIL_IMAP_PORT", default=993)
EMAIL_ACCOUNT = env("EMAIL_ACCOUNT", default="")
EMAIL_APP_PASSWORD = env("EMAIL_APP_PASSWORD", default="")

SMTP_HOST = env("SMTP_HOST", default="smtp.gmail.com")
SMTP_PORT = env.int("SMTP_PORT", default=587)
SMTP_USER = env("SMTP_USER", default="")
SMTP_PASSWORD = env("SMTP_PASSWORD", default="")
SMTP_USE_TLS = env.bool("SMTP_USE_TLS", default=True)

MONGO_HOST = env("MONGO_HOST", default="")
MONGO_PORT = env.int("MONGO_PORT", default=27017)
MONGO_DATABASE = env("MONGO_DATABASE", default="")

SLACK_API_TOKEN = env("SLACK_API_TOKEN", default="")

CATEGORY_OPTIONS = (
    "Software Development",
    "Mlops",
    "Data Analytics",
    "Cyber Security",
    "Devops",
    "SQA",
    "Business Analytics",
    "Data Engineering",
)
DEFAULT_CATEGORY = "Uncategorized"
CATEGORY_ALIASES = {
    "software development": "Software Development",
    "mlops": "Mlops",
    "ml ops": "Mlops",
    "data analytics": "Data Analytics",
    "cyber security": "Cyber Security",
    "cybersecurity": "Cyber Security",
    "devops": "Devops",
    "dev ops": "Devops",
    "sqa": "SQA",
    "business analytics": "Business Analytics",
    "data engineering": "Data Engineering",
}

# S3 Storage
AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY", default="")
AWS_S3_BUCKET_NAME = env("AWS_S3_BUCKET_NAME", default="")
AWS_S3_REGION = env("AWS_S3_REGION", default="us-east-1")
AWS_S3_RESUME_FOLDER = env("AWS_S3_RESUME_FOLDER", default="innos-resumes")
RESUME_AUTO_DELETE_DAYS = env.int("RESUME_AUTO_DELETE_DAYS", default=7)
