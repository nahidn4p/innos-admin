import os
from django.core.asgi import get_asgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "innos_admin.settings.dev")
application = get_asgi_application()
