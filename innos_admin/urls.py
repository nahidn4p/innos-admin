from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from apps.emails.models import Email
from apps.jobs.models import ProcessedJob
from apps.mailer.models import MailCampaign
from apps.resumes.models import ResumeParse


@login_required
def dashboard(request):
    context = {
        "email_count": Email.objects.count(),
        "job_count": ProcessedJob.objects.count(),
        "campaign_count": MailCampaign.objects.filter(owner=request.user).count(),
        "resume_count": ResumeParse.objects.filter(owner=request.user).count(),
    }
    return render(request, "dashboard.html", context)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", dashboard, name="dashboard"),
    path("accounts/", include("apps.accounts.urls")),
    path("emails/", include("apps.emails.urls")),
    path("jobs/", include("apps.jobs.urls")),
    path("mailer/", include("apps.mailer.urls")),
    path("resumes/", include("apps.resumes.urls")),
    path("datasync/", include("apps.datasync.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
