from django.contrib import admin
from .models import ProcessedJob

@admin.register(ProcessedJob)
class ProcessedJobAdmin(admin.ModelAdmin):
    list_display = ("job_id", "created_at")
    search_fields = ("job_id", "message_id")
    readonly_fields = ("created_at",)
