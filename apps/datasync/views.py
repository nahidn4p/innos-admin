from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from .models import SyncLog
from .tasks import sync_all_task


@login_required
def sync_dashboard(request):
    logs = SyncLog.objects.all()[:50]
    return render(request, "datasync/dashboard.html", {"logs": logs})


@login_required
@require_POST
def trigger_sync(request):
    task = sync_all_task.delay()
    if request.headers.get("HX-Request"):
        return HttpResponse(f'<span class="badge badge-info">Sync started. Task: {task.id[:8]}...</span>')
    return JsonResponse({"status": "started", "task_id": task.id})


@login_required
def sync_task_status(request, task_id):
    from celery.result import AsyncResult
    result = AsyncResult(task_id)
    response = {"state": result.state}
    if result.state == "SUCCESS":
        response["result"] = result.get()
    return JsonResponse(response)
