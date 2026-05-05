from django.contrib import admin
from .models import MailCampaign

@admin.register(MailCampaign)
class MailCampaignAdmin(admin.ModelAdmin):
    list_display = ("subject", "owner", "mode", "created_at")
    list_filter = ("mode", "created_at")
    search_fields = ("subject",)
    readonly_fields = ("created_at",)
