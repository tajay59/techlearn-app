from celery import Celery
from celery.schedules import crontab
from celery.signals import setup_logging

from config import settings
from techlearn_common.logs import configure_logging


@setup_logging.connect
def _log_like_the_services(**_):
    """Celery sets up no logging of its own when this signal has a receiver, so
    the lines of the worker and beat come out as JSON too."""
    configure_logging()


# The longest a conversion may take, in seconds. Redis gives a job that wasn't
# finished to a worker again after the visibility timeout (an hour unless set), so
# that is longer than any job can run. A job cut off by a restart doesn't wait for
# it: recover_stuck_pending puts its video in the queue again.
TIME_LIMIT = 6 * 3600

celery_app = Celery(
    "asset-svc",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["workers.transcode_task", "workers.purge_task"],
)

celery_app.conf.update(
    broker_transport_options={"visibility_timeout": TIME_LIMIT + 1800},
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
