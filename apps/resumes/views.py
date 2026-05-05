import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import FileResponse, HttpResponse, HttpResponseRedirect
from django.conf import settings
from .models import ResumeParse
from .tasks import generate_resume_task, generate_batch_resumes_task


@login_required
def resume_list(request):
    resumes = ResumeParse.objects.filter(owner=request.user)
    return render(request, "resumes/list.html", {"resumes": resumes})


@login_required
def resume_upload(request):
    if request.method == "POST":
        files = request.FILES.getlist("resume_files")
        if not files:
            messages.error(request, "No files uploaded.")
            return render(request, "resumes/upload.html")

        resume_ids = []
        for f in files:
            resume = ResumeParse.objects.create(
                original_file=f,
                owner=request.user,
            )
            resume_ids.append((resume.id, resume.original_file.path))

        if len(resume_ids) == 1:
            task = generate_resume_task.delay(
                resume_ids[0][1], resume_ids[0][0]
            )
        else:
            file_paths = [r[1] for r in resume_ids]
            task = generate_batch_resumes_task.delay(
                file_paths, resume_ids, request.user.id
            )
        messages.success(request, f"Resume processing started. Task ID: {task.id}")
        return redirect("resumes:list")
    return render(request, "resumes/upload.html")


@login_required
def resume_download(request, pk):
    resume = get_object_or_404(ResumeParse, pk=pk, owner=request.user)
    if resume.s3_url and not resume.s3_upload_failed:
        return HttpResponseRedirect(resume.s3_url)
    if resume.generated_resume:
        return FileResponse(resume.generated_resume.open("rb"), as_attachment=True)
    messages.error(request, "Generated resume not available yet.")
    return redirect("resumes:list")


@login_required
def resume_task_status(request, task_id):
    from celery.result import AsyncResult
    import json
    result = AsyncResult(task_id)
    response = {"state": result.state}
    if result.state == "PROGRESS":
        response["progress"] = result.info
    elif result.state == "SUCCESS":
        response["result"] = result.get()
    return HttpResponse(json.dumps(response), content_type="application/json")


@login_required
@require_POST
def resume_delete(request, pk):
    resume = get_object_or_404(ResumeParse, pk=pk, owner=request.user)
    resume.delete()
    messages.success(request, "Resume deleted.")
    return redirect("resumes:list")
