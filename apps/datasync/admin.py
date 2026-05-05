from django.contrib import admin
from .models import SyncLog

@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ("sync_type", "status", "records_synced", "started_at")
    list_filter = ("status", "sync_type", "started_at")
    readonly_fields = ("started_at", "completed_at")
