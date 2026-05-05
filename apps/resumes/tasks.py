import os
import tempfile
import zipfile
from datetime import datetime, timedelta
from celery import shared_task
from django.conf import settings
from django.core.files.base import ContentFile
from .models import ResumeParse
from .services import read_any_resume, extract_with_groq, apply_ATS_template


TEMPLATE_PATH = settings.BASE_DIR / "apps" / "resumes" / "main_resume.docx"


def upload_to_s3(file_bytes, s3_key):
    import boto3
    client = boto3.client(
        "s3",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.AWS_S3_REGION,
    )
    client.upload_fileobj(
        file_bytes,
        settings.AWS_S3_BUCKET_NAME,
        s3_key,
        ExtraArgs={"ContentType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    )
    return f"https://{settings.AWS_S3_BUCKET_NAME}.s3.{settings.AWS_S3_REGION}.amazonaws.com/{s3_key}"


@shared_task(bind=True)
def generate_resume_task(self, file_path, resume_id=None):
    try:
        raw_text = read_any_resume(file_path)
        data = extract_with_groq(raw_text)

        if not TEMPLATE_PATH.exists():
            if resume_id:
                resume = ResumeParse.objects.get(id=resume_id)
                resume.extracted_data = {"error": "Template file not found"}
                resume.save()
            return {"error": "Template file not found"}

        with open(TEMPLATE_PATH, "rb") as f:
            template_bytes = f.read()

        new_docx_bytes = apply_ATS_template(template_bytes, data)

        if resume_id:
            resume = ResumeParse.objects.get(id=resume_id)
            resume.extracted_data = data

            auto_delete_at = datetime.now() + timedelta(days=settings.RESUME_AUTO_DELETE_DAYS)
            resume.auto_delete_at = auto_delete_at

            original_name = os.path.splitext(os.path.basename(resume.original_file.name))[0]
            s3_key = f"{settings.AWS_S3_RESUME_FOLDER}/{original_name}_ATS.docx"

            uploaded_to_s3 = False
            if settings.AWS_S3_BUCKET_NAME and settings.AWS_ACCESS_KEY_ID:
                try:
                    s3_url = upload_to_s3(ContentFile(new_docx_bytes), s3_key)
                    resume.s3_key = s3_key
                    resume.s3_url = s3_url
                    resume.s3_upload_failed = False
                    uploaded_to_s3 = True
                except Exception as exc:
                    resume.s3_upload_failed = True
                    resume.s3_key = ""
                    resume.s3_url = ""
                    print(f"S3 upload failed, using local: {exc}")

            if not uploaded_to_s3:
                resume.generated_resume.save(
                    f"{original_name}_ATS.docx",
                    ContentFile(new_docx_bytes),
                    save=True,
                )
            resume.save()
            return {"status": "complete", "resume_id": resume_id}

        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
            tmp.write(new_docx_bytes)
            tmp_path = tmp.name

        return {"docx_path": tmp_path, "extracted_data": data}
    except Exception as exc:
        if resume_id:
            try:
                resume = ResumeParse.objects.get(id=resume_id)
                resume.extracted_data = {"error": str(exc)}
                resume.save()
            except ResumeParse.DoesNotExist:
                pass
        return {"error": str(exc)}


@shared_task(bind=True)
def generate_batch_resumes_task(self, file_paths, resume_id_mapping, user_id=None):
    try:
        total = len(file_paths)
        processed = 0
        errors = 0

        for idx, (resume_id, file_path) in enumerate(resume_id_mapping):
            try:
                raw_text = read_any_resume(file_path)
                data = extract_with_groq(raw_text)

                if not TEMPLATE_PATH.exists():
                    errors += 1
                    continue

                with open(TEMPLATE_PATH, "rb") as f:
                    template_bytes = f.read()

                new_docx_bytes = apply_ATS_template(template_bytes, data)

                resume = ResumeParse.objects.get(id=resume_id)
                resume.extracted_data = data
                resume.auto_delete_at = datetime.now() + timedelta(days=settings.RESUME_AUTO_DELETE_DAYS)
                original_name = os.path.splitext(os.path.basename(resume.original_file.name))[0]
                s3_key = f"{settings.AWS_S3_RESUME_FOLDER}/{original_name}_ATS.docx"

                uploaded_to_s3 = False
                if settings.AWS_S3_BUCKET_NAME and settings.AWS_ACCESS_KEY_ID:
                    try:
                        s3_url = upload_to_s3(ContentFile(new_docx_bytes), s3_key)
                        resume.s3_key = s3_key
                        resume.s3_url = s3_url
                        resume.s3_upload_failed = False
                        uploaded_to_s3 = True
                    except Exception as exc:
                        resume.s3_upload_failed = True
                        resume.s3_key = ""
                        resume.s3_url = ""
                        print(f"S3 upload failed, using local: {exc}")

                if not uploaded_to_s3:
                    resume.generated_resume.save(
                        f"{original_name}_ATS.docx",
                        ContentFile(new_docx_bytes),
                        save=True,
                    )
                resume.save()
                processed += 1
            except Exception as exc:
                errors += 1
                try:
                    resume = ResumeParse.objects.get(id=resume_id)
                    resume.extracted_data = {"error": str(exc)}
                    resume.save()
                except ResumeParse.DoesNotExist:
                    pass

        return {"status": "complete", "total": total, "processed": processed, "errors": errors}
    except Exception as exc:
        return {"error": str(exc)}


@shared_task(bind=True)
def auto_delete_expired_resumes(self):
    from datetime import datetime
    expired = ResumeParse.objects.filter(auto_delete_at__lte=datetime.now())
    count = expired.count()
    for resume in expired:
        resume.delete()
    return {"status": "complete", "deleted": count}
