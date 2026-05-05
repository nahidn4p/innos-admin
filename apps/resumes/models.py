import os
from django.db import models
from django.conf import settings


class ResumeParse(models.Model):
    original_file = models.FileField(upload_to="resumes/uploads/")
    extracted_data = models.JSONField(null=True, blank=True)
    generated_resume = models.FileField(upload_to="resumes/generated/", null=True, blank=True)
    s3_key = models.CharField(max_length=512, blank=True, default="", help_text="S3 object key if uploaded")
    s3_url = models.URLField(blank=True, default="", help_text="S3 download URL")
    s3_upload_failed = models.BooleanField(default=False, help_text="True if S3 upload failed, using local storage")
    auto_delete_at = models.DateTimeField(null=True, blank=True, help_text="Auto-deletion timestamp")
    created_at = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resume_parses"
    )

    class Meta:
        db_table = "resumes_resumeparse"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Resume by {self.owner.username} at {self.created_at}"

    def storage_location(self):
        if self.s3_key and not self.s3_upload_failed:
            return "S3"
        return "Local"

    def delete_files(self):
        if self.s3_key and not self.s3_upload_failed:
            try:
                import boto3
                from botocore.exceptions import ClientError
                client = boto3.client(
                    "s3",
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                    region_name=settings.AWS_S3_REGION,
                )
                client.delete_object(Bucket=settings.AWS_S3_BUCKET_NAME, Key=self.s3_key)
            except Exception:
                pass

        if self.original_file:
            try:
                if os.path.exists(self.original_file.path):
                    os.remove(self.original_file.path)
            except Exception:
                pass

        if self.generated_resume:
            try:
                if os.path.exists(self.generated_resume.path):
                    os.remove(self.generated_resume.path)
            except Exception:
                pass

    def delete(self, *args, **kwargs):
        self.delete_files()
        super().delete(*args, **kwargs)
