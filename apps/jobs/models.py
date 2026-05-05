import json
from django.db import models
from django.conf import settings


class ProcessedJob(models.Model):
    job_id = models.CharField(max_length=10, unique=True, null=True, blank=True)
    message_id = models.CharField(max_length=512, unique=True)
    job_details = models.JSONField(null=True, blank=True)
    top_requirements = models.JSONField(null=True, blank=True, default=list)
    recruiter_questions = models.JSONField(null=True, blank=True, default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "jobs_processedjob"
        ordering = ["-created_at"]

    def __str__(self):
        details = self.job_details or {}
        return f"Job {self.job_id}: {details.get('title', 'Unknown')}"
