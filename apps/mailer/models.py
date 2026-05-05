import csv
import io
from django.db import models
from django.conf import settings


class MailCampaign(models.Model):
    subject = models.CharField(max_length=512)
    html_template = models.TextField()
    mode = models.CharField(max_length=10, choices=[("simple", "Simple"), ("csv", "CSV")], default="simple")
    default_name = models.CharField(max_length=255, default="there")
    recipients_text = models.TextField(blank=True, default="", help_text="Comma-separated emails for simple mode")
    csv_file = models.FileField(upload_to="mailer/csv/", null=True, blank=True)
    csv_name_column = models.CharField(max_length=100, default="name")
    csv_email_column = models.CharField(max_length=100, default="email")
    send_delay = models.FloatField(default=0.5, help_text="Delay between sends in seconds")
    created_at = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mail_campaigns"
    )

    class Meta:
        db_table = "mailer_mailcampaign"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} by {self.owner.username}"

    def get_recipients(self):
        if self.mode == "simple":
            recipients = []
            for part in self.recipients_text.split(","):
                email_addr = part.strip()
                if email_addr and "@" in email_addr:
                    local_part = email_addr.split("@", 1)[0]
                    name = local_part.replace(".", " ").replace("_", " ").title()
                    recipients.append((name, email_addr))
            return recipients
        elif self.csv_file:
            recipients = []
            try:
                with self.csv_file.open("r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        email_addr = (row.get(self.csv_email_column) or "").strip()
                        name = (row.get(self.csv_name_column) or "").strip()
                        if email_addr and "@" in email_addr:
                            recipients.append((name or None, email_addr))
            except Exception:
                pass
            return recipients
        return []
