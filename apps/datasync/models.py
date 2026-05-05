from django.db import models
from django.conf import settings


class SyncLog(models.Model):
    sync_type = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=[
        ("success", "Success"), ("failed", "Failed"), ("running", "Running")
    ])
    records_synced = models.IntegerField(default=0)
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "datasync_synclog"
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.sync_type} - {self.status} at {self.started_at}"
