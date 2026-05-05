from django.contrib import admin
from .models import ResumeParse

@admin.register(ResumeParse)
class ResumeParseAdmin(admin.ModelAdmin):
    list_display = ("owner", "created_at")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)
