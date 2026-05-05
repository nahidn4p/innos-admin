import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "innos_admin.settings.dev")
application = get_wsgi_application()
