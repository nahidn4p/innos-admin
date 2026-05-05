from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from .models import ProcessedJob
from .tasks import process_single_job, process_bulk_jobs


@login_required
def job_list(request):
    jobs = ProcessedJob.objects.select_related().all()
    category = request.GET.get("category", "")
    if category:
        from django.db.models import Q
        jobs = jobs.filter(job_details__contains={"category": category})
    return render(request, "jobs/list.html", {"jobs": jobs, "category": category})


@login_required
def job_detail(request, job_id):
    job = get_object_or_404(ProcessedJob, job_id=job_id)
    return render(request, "jobs/detail.html", {"job": job})


@login_required
@require_POST
def job_extract(request, job_id):
    force = request.POST.get("force", "false") == "true"
    task = process_single_job.delay(job_id, force=force)
    if request.headers.get("HX-Request"):
        return HttpResponse(f'<span class="badge badge-info">Extraction started. Task: {task.id[:8]}...</span>')
    return JsonResponse({"status": "started", "task_id": task.id})


@login_required
@require_POST
def job_extract_bulk(request):
    force = request.POST.get("force", "false") == "true"
    task = process_bulk_jobs.delay(force=force)
    if request.headers.get("HX-Request"):
        return HttpResponse(f'<span class="badge badge-info">Bulk extraction started. Task: {task.id[:8]}...</span>')
    return JsonResponse({"status": "started", "task_id": task.id})


@login_required
def job_section(request, job_id, section):
    valid_sections = ("job_details", "top_requirements", "recruiter_questions")
    if section not in valid_sections:
        return JsonResponse({"error": f"Unknown section. Allowed: {list(valid_sections)}"}, status=400)
    job = get_object_or_404(ProcessedJob, job_id=job_id)
    data = getattr(job, section, None)
    if data is None:
        return JsonResponse({"error": f"Section {section!r} not yet populated"}, status=404)
    return JsonResponse({"job_id": job_id, "section": section, "data": data})
