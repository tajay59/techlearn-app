from celery import Celery
from celery.schedules import crontab

from config import settings
from utils.logging_config import configure_logging

configure_logging()

celery_app = Celery(
    "asset-svc",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["workers.transcode_task", "workers.purge_task"],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    result_expires=86400,  # 24 h
    beat_schedule={
        "purge-trash-daily": {
            "task": "workers.purge_task.purge_trash",
            "schedule": crontab(hour=3, minute=0),
        },
        "recover-stuck-pending": {
            "task": "workers.purge_task.recover_stuck_pending",
            "schedule": crontab(minute="*/15"),
        },
    },
)
