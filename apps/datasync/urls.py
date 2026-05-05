from django.urls import path
from . import views

app_name = "datasync"

urlpatterns = [
    path("", views.sync_dashboard, name="dashboard"),
    path("trigger/", views.trigger_sync, name="trigger"),
    path("task/<str:task_id>/status/", views.sync_task_status, name="task_status"),
]
