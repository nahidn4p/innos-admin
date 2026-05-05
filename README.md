# Innos Admin

Unified Django web application merging 5 separate projects into a single authenticated, web-based platform.

## Projects Merged

| Original Project | Purpose | Merged Into |
|---|---|---|
| **email-parser** | IMAP email fetching with SQLite storage | `emails` app |
| **Mail-Application** | Tkinter bulk HTML mailer GUI | `mailer` app |
| **Mail-fetcher** | IMAP fetch + Groq LLM job extraction + FastAPI API | `emails` + `jobs` apps |
| **resume-script** | Gradio resume parser/ATS cloner | `resumes` app |
| **load_db** | Django PostgreSQL→MongoDB sync with cron | `datasync` app |

## Architecture

- **Django** — Web framework with custom user authentication
- **Django REST Framework** — API endpoints (optional, available)
- **Celery + Redis** — Async task processing (email fetch, LLM extraction, resume generation, mail sending, data sync)
- **Celery Beat** — Scheduled tasks (replaces cron jobs)
- **Flower** — Real-time Celery task monitoring dashboard
- **PostgreSQL** — Primary database (SQLite for dev)
- **MongoDB** — Analytics/cart data from PostgreSQL sync
- **AWS S3** — Cloud storage for generated resumes with auto-delete
- **HTMX** — Dynamic UI interactions without page reloads
- **Docker Compose** — Local development stack

## Django Apps

| App | Features |
|---|---|
| `accounts` | User registration, login, logout, custom User model with roles |
| `emails` | IMAP email fetching, sender parsing, job ID allocation, search |
| `jobs` | LLM job description extraction, salary parsing, category classification, bulk processing |
| `mailer` | Bulk SMTP campaigns, HTML templates, CSV/simple recipient modes, progress tracking |
| `resumes` | PDF/DOCX/TXT parsing, ATS template cloning, S3 upload, auto-delete, batch processing |
| `datasync` | PostgreSQL→MongoDB sync, Slack notifications, sync history |

## Quick Start

### 1. Clone & Environment

```bash
cd innos-admin
cp .env.example .env
# Edit .env with your credentials (see Configuration below)
```

### 2. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Database Setup

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 4. Copy Resume Template

```bash
# Copy the ATS template from the original resume-script project
cp /path/to/resume-script/main_resume.docx apps/resumes/
```

### 5. Start Redis (required for Celery)

```bash
redis-server --daemonize yes
```

### 6. Run Development Server

```bash
python manage.py runserver
```

Visit **http://localhost:8000**

### 7. Start Celery Worker

```bash
celery -A innos_admin worker -l info -E
```

The `-E` flag enables task events for Flower monitoring.

### 8. Start Celery Beat (Scheduled Tasks)

```bash
celery -A innos_admin beat -l info
```

### 9. Start Flower (Task Monitoring)

```bash
celery -A innos_admin flower --port=5555
```

Visit **http://localhost:5555** for real-time task monitoring.

### Docker (Alternative)

```bash
docker-compose up -d    # Starts: db, redis, mongodb, web, celery_worker, celery_beat, flower
```

## Configuration

All settings via `.env` file. See `.env.example` for all options.

### Required Settings

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django secret key |
| `GROQ_API_KEY` | LLM processing (jobs extraction, resume parsing) |
| `EMAIL_ACCOUNT` / `EMAIL_APP_PASSWORD` | IMAP email fetching |
| `SMTP_USER` / `SMTP_PASSWORD` | Bulk email sending |
| `REDIS_URL` | Celery broker (default: `redis://localhost:6379/0`) |
| `DATABASE_URL` | PostgreSQL connection (dev uses SQLite by default) |

### Optional Settings

| Variable | Purpose | Default |
|---|---|---|
| `GROQ_MODEL` | Groq LLM model | `llama-3.1-8b-instant` |
| `MONGO_HOST` | MongoDB connection string | — |
| `MONGO_DATABASE` | MongoDB database name | — |
| `SLACK_API_TOKEN` | Slack notifications for data sync | — |
| `AWS_ACCESS_KEY_ID` | S3 upload for resumes | — |
| `AWS_SECRET_ACCESS_KEY` | S3 upload for resumes | — |
| `AWS_S3_BUCKET_NAME` | S3 bucket name | — |
| `AWS_S3_REGION` | S3 region | `us-east-1` |
| `AWS_S3_RESUME_FOLDER` | S3 folder for resumes | `innos-resumes` |
| `RESUME_AUTO_DELETE_DAYS` | Auto-delete expired resumes | `7` |

## Features

### Email Management
- Fetch emails via IMAP with automatic **6-digit job ID** allocation (collision-free)
- Parse sender info (email, first name, last name)
- Extract email bodies (plain text preferred, HTML fallback)
- Search and filter by subject or sender
- One-click fetch with HTMX async feedback

### Job Description Extraction
- **Groq LLM** extraction from forwarded emails (`FWD:` / `FW:` subject prefix)
- Auto-detects: title, company, location, experience, salary, description
- Extracts **top 5 requirements** and **recruiter questions**
- Category classification: Software Dev, MLOps, Data Analytics, Cyber Security, DevOps, SQA, Business Analytics, Data Engineering
- Bulk processing of all forwarded emails
- Cached results with **re-extraction** support

### Bulk Mailer
- Create email campaigns with HTML templates
- **Simple mode**: comma-separated emails with auto name inference
- **CSV mode**: upload CSV with configurable name/email columns
- Personalization with `{{name}}` placeholder
- Configurable send delay between emails (avoid rate limits)
- Progress tracking via Celery
- **Delete campaigns** with confirmation

### Resume Processing
- Upload **PDF, DOCX, or TXT** resumes (single or batch)
- **Groq LLM** data extraction: name, contact, experience, education, skills
- **ATS-compliant** template generation with professional skill matrix
- Experience years calculation with smart date parsing
- **S3 upload**: auto-uploads generated resumes to AWS S3
- **S3 fallback**: if S3 upload fails, saves locally with visible status badge
- **Auto-delete**: resumes auto-expire after configurable days (default: 7)
- Batch processing with ZIP download
- **Delete resumes** (removes S3 + local files + DB record)

### Data Sync (PostgreSQL → MongoDB)
- Scheduled sync of cart, delivery, service, resume, and transaction data
- Multiple collection support with configurable names
- **Slack notifications** on sync start
- Sync history with status tracking (success/failed/running)
- Manual trigger from dashboard

### Flower Task Monitoring
- Real-time task execution status
- Worker statistics and health
- Task history with results
- Broker (Redis) monitoring
- Access at **http://localhost:5555**

## Scheduled Tasks (Celery Beat)

| Task | Schedule | Purpose |
|---|---|---|
| Auto-delete expired resumes | Every 24 hours | Removes resumes past `auto_delete_at` timestamp |
| Sync data to MongoDB | Every 6 hours | PostgreSQL → MongoDB pipeline |
| Fetch emails | Every 6 hours | IMAP inbox sync |

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/emails/fetch/` | Trigger email fetch |
| POST | `/emails/fetch/ajax/` | Email fetch (JSON response) |
| GET | `/emails/` | List all emails |
| GET | `/emails/<pk>/` | Email detail |
| GET | `/jobs/` | List processed jobs |
| GET | `/jobs/<job_id>/` | Job detail |
| POST | `/jobs/<job_id>/extract/` | Extract single job (with `force=true`) |
| POST | `/jobs/extract-bulk/` | Bulk extract all forwarded emails |
| GET | `/jobs/<job_id>/section/<section>/` | Get specific job section JSON |
| GET | `/mailer/` | List campaigns |
| POST | `/mailer/create/` | Create campaign |
| POST | `/mailer/<pk>/send/` | Send campaign |
| POST | `/mailer/<pk>/delete/` | Delete campaign |
| GET | `/mailer/task/<task_id>/status/` | Check send progress |
| GET | `/resumes/` | List processed resumes |
| POST | `/resumes/upload/` | Upload resumes |
| GET | `/resumes/<pk>/download/` | Download generated resume (or S3 redirect) |
| POST | `/resumes/<pk>/delete/` | Delete resume |
| GET | `/datasync/` | Sync dashboard |
| POST | `/datasync/trigger/` | Trigger full sync |

## Production Deployment

### Using Gunicorn

```bash
# Set DEBUG=False in .env
# Configure ALLOWED_HOSTS
# Use production DATABASE_URL (PostgreSQL)

gunicorn innos_admin.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

### Using Docker Compose

```bash
docker-compose up -d
```

### Service Checklist

- [x] Redis running (Celery broker)
- [x] PostgreSQL running (primary database)
- [x] MongoDB running (analytics storage)
- [x] Gunicorn/Django running (web server)
- [x] Celery worker running (task processing)
- [x] Celery beat running (scheduled tasks)
- [x] Flower running (monitoring, optional)

## File Structure

```
innos-admin/
├── manage.py
├── innos_admin/
│   ├── settings/
│   │   ├── base.py       # Shared settings + env vars
│   │   ├── dev.py        # Dev overrides (SQLite, Celery Beat)
│   │   └── prod.py       # Production overrides
│   ├── celery.py         # Celery app config
│   ├── urls.py           # Dashboard + app routes
│   └── wsgi.py / asgi.py
├── apps/
│   ├── accounts/         # Auth (login, register, logout)
│   ├── emails/           # IMAP fetch, storage, search
│   ├── jobs/             # LLM extraction, services
│   ├── mailer/           # SMTP campaigns, tasks
│   ├── resumes/          # Parsing, ATS, S3, auto-delete
│   └── datasync/         # PostgreSQL → MongoDB, utils
├── templates/            # 14 HTML templates (HTMX)
├── static/               # CSS, JS
├── media/                # Uploaded files
├── docker-compose.yml    # Full dev stack
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Tech Stack

- **Backend**: Django 5+, Celery 5+, Redis, Groq AI
- **Database**: PostgreSQL (prod), SQLite (dev), MongoDB (analytics)
- **Storage**: AWS S3 (cloud), local filesystem (fallback)
- **Frontend**: Django Templates, HTMX (no JS framework needed)
- **Monitoring**: Flower (Celery task UI)
- **Notifications**: Slack SDK
- **Deployment**: Docker Compose, Gunicorn
