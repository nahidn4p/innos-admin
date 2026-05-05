from celery import shared_task
from django.conf import settings
from apps.emails.models import Email
from .models import ProcessedJob
from .services import extract_salary, reduce_salary, extract_job_payload, EMPTY_PAYLOAD


@shared_task(bind=True)
def process_single_job(self, job_id, force=False):
    if not force:
        existing = ProcessedJob.objects.filter(job_id=job_id, job_details__isnull=False).first()
        if existing:
            return {
                "job_details": existing.job_details,
                "top_requirements": existing.top_requirements or [],
                "recruiter_questions": existing.recruiter_questions or [],
                "source": "cache",
            }

    email_obj = Email.objects.filter(job_id=job_id).first()
    if not email_obj:
        return {"error": f"No email found with job_id={job_id!r}"}

    salary_raw = extract_salary(email_obj.body)
    final_salary = reduce_salary(salary_raw)
    payload = extract_job_payload(email_obj.body, final_salary)

    ProcessedJob.objects.update_or_create(
        message_id=email_obj.message_id,
        defaults={
            "job_id": job_id,
            "job_details": payload["job_details"],
            "top_requirements": payload["top_requirements"],
            "recruiter_questions": payload["recruiter_questions"],
        },
    )
    payload["source"] = "llm"
    return payload


@shared_task(bind=True)
def process_bulk_jobs(self, force=False):
    emails = Email.objects.filter(subject__istartswith="FWD:") | Email.objects.filter(subject__istartswith="FW:")
    results = {}
    for email_obj in emails:
        if not email_obj.job_id:
            continue
        try:
            result = process_single_job.delay(email_obj.job_id, force=force)
            results[email_obj.job_id] = {"status": "queued", "task_id": result.id}
        except Exception as exc:
            results[email_obj.job_id] = {"status": "error", "error": str(exc)}
    return results
