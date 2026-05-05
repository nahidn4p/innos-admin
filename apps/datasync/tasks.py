import os
from datetime import datetime
from celery import shared_task
from django.conf import settings
import psycopg2
from pymongo import MongoClient
from .models import SyncLog
from .utils import (
    convert_objects_to_iso, query_objects_to_dicts,
    Q_MCART_PURCHASED, Q_DELIV_OPT, Q_SERV_OPT, Q_RESUME,
    Q_TRACK_TRANSAC_ID_EMAIL, Q_MCART_CANCELLED, Q_REFUND_REQUESTS,
    Q_GUEST_UPLOADED_RESUMES,
)


def fetch_from_postgres(query, host, port, database, user, password):
    conn = psycopg2.connect(host=host, port=port, database=database, user=user, password=password)
    cursor = conn.cursor()
    cursor.execute(query)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    rows = convert_objects_to_iso(rows)
    return rows, columns


def load_to_mongodb(data, collection_name, mongo_host, mongo_port, mongo_database):
    client = MongoClient(mongo_host, int(mongo_port))
    db = client[mongo_database]
    collection = db[collection_name]
    if data:
        collection.insert_many(data)
    client.close()


@shared_task(bind=True)
def sync_query_to_mongo(self, query, collection_name):
    sync_log = SyncLog.objects.create(sync_type=collection_name, status="running")
    try:
        db_settings = settings.DATABASES["default"]
        rows, columns = fetch_from_postgres(
            query,
            host=db_settings.get("HOST", ""),
            port=int(db_settings.get("PORT", 5432)),
            database=db_settings.get("NAME", ""),
            user=db_settings.get("USER", ""),
            password=db_settings.get("PASSWORD", ""),
        )
        data_dicts = query_objects_to_dicts(rows, columns)
        load_to_mongodb(
            data_dicts, collection_name,
            settings.MONGO_HOST, settings.MONGO_PORT, settings.MONGO_DATABASE,
        )
        sync_log.status = "success"
        sync_log.records_synced = len(data_dicts)
    except Exception as exc:
        sync_log.status = "failed"
        sync_log.error_message = str(exc)
    finally:
        sync_log.completed_at = datetime.now()
        sync_log.save()
    return {"collection": collection_name, "status": sync_log.status, "records": sync_log.records_synced}


@shared_task(bind=True)
def sync_all_task(self):
    import environ
    env = environ.Env()
    environ.Env.read_env(env_file=str(settings.BASE_DIR / ".env"))

    queries_and_collections = [
        (Q_MCART_PURCHASED, env("MONGO_MCART_COLLECTION", default="ccv1_mcart_processing")),
        (Q_DELIV_OPT, env("MONGO_DELIV_OPT_COLLECTION", default="ccv1_mcart_deliv_opt")),
        (Q_SERV_OPT, env("MONGO_SERV_OPT_COLLECTION", default="ccv1_mcart_serv_opt")),
        (Q_RESUME, env("MONGO_RESUME_COLLECTION", default="ccv1_resume")),
        (Q_TRACK_TRANSAC_ID_EMAIL, env("MONGO_TRACK_TRANSAC_EMAIL_COLLECTION", default="ccv1_track_transac_email")),
        (Q_MCART_CANCELLED, env("MONGO_MCART_CANCELLED_COLLECTION", default="ccv1_mcart_cancelled")),
        (Q_REFUND_REQUESTS, env("MONGO_REFUND_REQUESTS_COLLECTION", default="order_paypal_refund_requests")),
        (Q_GUEST_UPLOADED_RESUMES, env("MONGO_GUEST_UPLOADED_RESUMES_COLLECTION", default="guest_uploaded_resumes")),
    ]
    results = []
    for query, collection in queries_and_collections:
        if not collection:
            continue
        result = sync_query_to_mongo.delay(query, collection)
        results.append({"collection": collection, "task_id": result.id})

    if settings.SLACK_API_TOKEN:
        try:
            from slack_sdk import WebClient
            client = WebClient(token=settings.SLACK_API_TOKEN)
            client.chat_postMessage(
                channel="#loaddb",
                text=f">>>>>>> ccv1 data sync started at {datetime.now()} <<<<<<"
            )
        except Exception:
            pass

    return {"tasks": results}
