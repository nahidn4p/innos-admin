import imaplib
import email
from email.header import decode_header
import re
from celery import shared_task
from django.conf import settings
from .models import Email


def decode_mime_words(s):
    if not s:
        return ""
    decoded_parts = decode_header(s)
    result = ""
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="ignore")
        else:
            result += part
    return result


def parse_sender(sender_raw):
    if not sender_raw:
        return "", "", ""
    email_match = re.search(r"<([^>]+)>", sender_raw)
    sender_email = email_match.group(1) if email_match else ""
    display_name = sender_raw
    if email_match:
        display_name = sender_raw[: email_match.start()].strip()
    display_name = display_name.strip("\"' ")
    if not sender_email:
        bare_email = re.search(r"[\w\.\-\+]+@[\w\.\-]+\.\w+", display_name)
        if bare_email:
            sender_email = bare_email.group(0)
            display_name = (
                display_name[: bare_email.start()] + display_name[bare_email.end():]
            )
            display_name = display_name.strip("\"' ")
    name_parts = display_name.split()
    if len(name_parts) == 0:
        first_name, last_name = "", ""
    elif len(name_parts) == 1:
        first_name, last_name = name_parts[0], ""
    else:
        first_name, last_name = name_parts[0], " ".join(name_parts[1:])
    return sender_email, first_name, last_name


def extract_body(msg):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition"))
            try:
                payload = part.get_payload(decode=True)
                if not payload:
                    continue
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    return payload.decode(errors="ignore")
                elif content_type == "text/html" and "attachment" not in content_disposition:
                    body = payload.decode(errors="ignore")
            except Exception:
                continue
    else:
        try:
            body = msg.get_payload(decode=True).decode(errors="ignore")
        except Exception:
            pass
    return body


@shared_task(bind=True, ignore_result=False)
def fetch_emails_task(self, user_id=None):
    used_job_ids = set(Email.objects.filter(job_id__isnull=False).values_list("job_id", flat=True))
    mail = imaplib.IMAP4_SSL(settings.EMAIL_IMAP_SERVER, settings.EMAIL_IMAP_PORT)
    mail.login(settings.EMAIL_ACCOUNT, settings.EMAIL_APP_PASSWORD)
    mail.select("INBOX")
    status, messages = mail.search(None, "ALL")
    email_ids = messages[0].split()
    total = len(email_ids)
    saved = 0

    for email_id in email_ids:
        status, msg_data = mail.fetch(email_id, "(RFC822)")
        if not msg_data or not isinstance(msg_data[0], tuple):
            continue
        raw_email = msg_data[0][1]
        if not isinstance(raw_email, (bytes, bytearray)):
            continue
        msg = email.message_from_bytes(raw_email)
        message_id = msg.get("Message-ID", str(email_id))

        if Email.objects.filter(message_id=message_id).exists():
            continue

        job_id = Email.allocate_job_id(message_id, used_job_ids)
        used_job_ids.add(job_id)
        sender = msg.get("From", "")
        sender_email, first_name, last_name = parse_sender(sender)
        subject = decode_mime_words(msg.get("Subject", ""))
        date = msg.get("Date", "")
        body = extract_body(msg)

        owner = None
        if user_id:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                owner = User.objects.get(id=user_id)
            except User.DoesNotExist:
                pass

        Email.objects.create(
            job_id=job_id,
            message_id=message_id,
            sender=sender,
            sender_email=sender_email,
            first_name=first_name,
            last_name=last_name,
            subject=subject,
            date=date,
            body=body,
            owner=owner,
        )
        saved += 1

    mail.logout()
    return {"total": total, "saved": saved}
