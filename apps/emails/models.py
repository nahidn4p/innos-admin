import hashlib
from django.db import models
from django.conf import settings


class Email(models.Model):
    job_id = models.CharField(max_length=10, unique=True, null=True, blank=True)
    message_id = models.CharField(max_length=512, unique=True)
    sender = models.CharField(max_length=512)
    sender_email = models.EmailField(max_length=254, blank=True, default="")
    first_name = models.CharField(max_length=255, blank=True, default="")
    last_name = models.CharField(max_length=255, blank=True, default="")
    subject = models.TextField()
    date = models.CharField(max_length=255, blank=True, default="")
    body = models.TextField(blank=True, default="")
    fetched_at = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="emails", null=True
    )

    class Meta:
        db_table = "emails_email"
        ordering = ["-fetched_at"]
        indexes = [models.Index(fields=["job_id"]), models.Index(fields=["sender_email"])]

    def __str__(self):
        return f"{self.subject[:50]} from {self.sender_email}"

    @staticmethod
    def allocate_job_id(message_id, used_job_ids):
        JOB_ID_DIGITS = 6
        JOB_ID_SPACE = 10 ** JOB_ID_DIGITS
        digest = hashlib.sha256((message_id or "").encode("utf-8")).hexdigest()
        start = int(digest[:12], 16) % JOB_ID_SPACE
        for offset in range(JOB_ID_SPACE):
            candidate = f"{(start + offset) % JOB_ID_SPACE:0{JOB_ID_DIGITS}d}"
            if candidate not in used_job_ids:
                return candidate
        raise RuntimeError("Unable to allocate unique 6-digit job_id")
