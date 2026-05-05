from django.contrib import admin
from .models import Email


@admin.register(Email)
class EmailAdmin(admin.ModelAdmin):
    list_display = ("subject", "sender_email", "job_id", "fetched_at")
    list_filter = ("fetched_at",)
    search_fields = ("subject", "sender_email", "body")
    readonly_fields = ("fetched_at",)
