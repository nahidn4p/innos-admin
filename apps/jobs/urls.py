from django.urls import path
from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.job_list, name="list"),
    path("extract-bulk/", views.job_extract_bulk, name="extract_bulk"),
    path("<str:job_id>/", views.job_detail, name="detail"),
    path("<str:job_id>/extract/", views.job_extract, name="extract"),
    path("<str:job_id>/section/<str:section>/", views.job_section, name="section"),
]
