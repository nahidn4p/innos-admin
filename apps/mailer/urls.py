from django.urls import path
from . import views

app_name = "mailer"

urlpatterns = [
    path("", views.campaign_list, name="list"),
    path("create/", views.campaign_create, name="create"),
    path("<int:pk>/", views.campaign_detail, name="detail"),
    path("<int:pk>/send/", views.campaign_send, name="send"),
    path("<int:pk>/delete/", views.campaign_delete, name="delete"),
    path("task/<str:task_id>/status/", views.campaign_task_status, name="task_status"),
]
