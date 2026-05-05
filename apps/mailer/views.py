from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import MailCampaign
from .tasks import send_campaign_task


@login_required
def campaign_list(request):
    campaigns = MailCampaign.objects.filter(owner=request.user)
    return render(request, "mailer/list.html", {"campaigns": campaigns})


@login_required
def campaign_create(request):
    if request.method == "POST":
        campaign = MailCampaign(
            subject=request.POST.get("subject", ""),
            html_template=request.POST.get("html_template", ""),
            mode=request.POST.get("mode", "simple"),
            default_name=request.POST.get("default_name", "there"),
            recipients_text=request.POST.get("recipients_text", ""),
            csv_name_column=request.POST.get("csv_name_column", "name"),
            csv_email_column=request.POST.get("csv_email_column", "email"),
            send_delay=float(request.POST.get("send_delay", 0.5)),
            owner=request.user,
        )
        if "csv_file" in request.FILES:
            campaign.csv_file = request.FILES["csv_file"]
        campaign.save()
        messages.success(request, "Campaign created.")
        return redirect("mailer:list")
    return render(request, "mailer/create.html")


@login_required
def campaign_detail(request, pk):
    campaign = get_object_or_404(MailCampaign, pk=pk, owner=request.user)
    return render(request, "mailer/detail.html", {"campaign": campaign})


@login_required
@require_POST
def campaign_send(request, pk):
    campaign = get_object_or_404(MailCampaign, pk=pk, owner=request.user)
    recipients = campaign.get_recipients()
    if not recipients:
        messages.error(request, "No valid recipients found.")
        return redirect("mailer:detail", pk=pk)
    task = send_campaign_task.delay(campaign.id)
    messages.success(request, f"Campaign sending started. Task ID: {task.id}")
    return redirect("mailer:detail", pk=pk)


@login_required
def campaign_task_status(request, task_id):
    from celery.result import AsyncResult
    result = AsyncResult(task_id)
    response = {"state": result.state}
    if result.state == "PROGRESS":
        response["progress"] = result.info
    elif result.state == "SUCCESS":
        response["result"] = result.get()
    return JsonResponse(response)


@login_required
@require_POST
def campaign_delete(request, pk):
    campaign = get_object_or_404(MailCampaign, pk=pk, owner=request.user)
    campaign.delete()
    messages.success(request, "Campaign deleted.")
    return redirect("mailer:list")
