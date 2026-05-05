from .base import *
import os

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

#TO work without celery

# CELERY_TASK_ALWAYS_EAGER = True
# CELERY_TASK_EAGER_PROPAGATES = True
# CELERY_TASK_STORE_EAGER_RESULT = False

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Flower
FLOWER_PORT = 5555

CELERY_BEAT_SCHEDULE = {
    "auto-delete-expired-resumes": {
        "task": "apps.resumes.tasks.auto_delete_expired_resumes",
        "schedule": 86400.0,
    },
    "sync-data-to-mongo": {
        "task": "apps.datasync.tasks.sync_all_task",
        "schedule": 21600.0,
    },
    "fetch-emails": {
        "task": "apps.emails.tasks.fetch_emails_task",
        "schedule": 21600.0,
    },
}
