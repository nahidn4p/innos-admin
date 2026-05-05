from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Email
from .tasks import fetch_emails_task


@login_required
def email_list(request):
    emails = Email.objects.select_related("owner").all()
    search = request.GET.get("q", "")
    if search:
        emails = emails.filter(subject__icontains=search) | emails.filter(sender_email__icontains=search)
    return render(request, "emails/list.html", {"emails": emails, "search": search})


@login_required
def email_detail(request, pk):
    email_obj = get_object_or_404(Email, pk=pk)
    return render(request, "emails/detail.html", {"email": email_obj})


@login_required
@require_POST
def fetch_emails(request):
    task = fetch_emails_task.delay(user_id=request.user.id)
    if request.headers.get("HX-Request"):
        from django.http import HttpResponse
        return HttpResponse(f'<span class="badge badge-info">Fetch started. Task: {task.id[:8]}...</span>')
    messages.success(request, f"Email fetch started. Task ID: {task.id}")
    return redirect("emails:list")


@login_required
def fetch_emails_ajax(request):
    if request.method == "POST":
        task = fetch_emails_task.delay(user_id=request.user.id)
        return JsonResponse({"status": "started", "task_id": task.id})
    return JsonResponse({"error": "POST required"}, status=400)
