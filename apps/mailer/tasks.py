import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from celery import shared_task
from django.conf import settings


@shared_task(bind=True)
def send_campaign_task(self, campaign_id):
    from apps.mailer.models import MailCampaign
    campaign = MailCampaign.objects.get(id=campaign_id)
    recipients = campaign.get_recipients()
    if not recipients:
        return {"status": "error", "message": "No valid recipients"}

    results = {"total": len(recipients), "sent": 0, "failed": 0, "errors": []}
    template = campaign.html_template

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

            for idx, (name, recipient_email) in enumerate(recipients, start=1):
                display_name = name if name else campaign.default_name
                personalized_html = template.replace("{{name}}", display_name)

                msg = MIMEMultipart("alternative")
                msg["From"] = settings.SMTP_USER
                msg["To"] = recipient_email
                msg["Subject"] = campaign.subject
                msg.attach(MIMEText(personalized_html, "html"))

                try:
                    server.send_message(msg)
                    results["sent"] += 1
                except Exception as exc:
                    results["failed"] += 1
                    results["errors"].append({"email": recipient_email, "error": str(exc)})

                self.update_state(state="PROGRESS", meta={
                    "current": idx, "total": len(recipients),
                    "sent": results["sent"], "failed": results["failed"],
                })

                if campaign.send_delay > 0:
                    time.sleep(campaign.send_delay)

    except Exception as exc:
        return {"status": "error", "message": f"SMTP connection failed: {exc}"}

    results["status"] = "completed"
    return results
