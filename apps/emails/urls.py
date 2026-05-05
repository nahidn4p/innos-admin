from django.urls import path
from . import views

app_name = "emails"

urlpatterns = [
    path("", views.email_list, name="list"),
    path("<int:pk>/", views.email_detail, name="detail"),
    path("fetch/", views.fetch_emails, name="fetch"),
    path("fetch/ajax/", views.fetch_emails_ajax, name="fetch_ajax"),
]
