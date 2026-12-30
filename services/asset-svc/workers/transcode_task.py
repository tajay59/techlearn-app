import asyncio
import json
import time
from datetime import UTC, datetime

import pymongo
import redis as sync_redis
import structlog
from celery import Task
from celery.exceptions import SoftTimeLimitExceeded

from celery_app import TIME_LIMIT, celery_app
from config import settings
from storage import storage
from techlearn_common.event_fields import event_key, with_event_fields
from techlearn_common.kafka import connection
from workers.ffmpeg_worker import extract_thumbnail, run_ffmpeg

logger = structlog.get_logger()


_mongo_client: pymongo.MongoClient | None = None


def _get_db():
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = pymongo.MongoClient(
            settings.mongo_uri,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            maxPoolSize=20,
        )
    return _mongo_client[settings.mongo_db_name]


def _get_redis():
    return sync_redis.from_url(settings.redis_url, decode_responses=True)


def _publish_progress(r, asset_id: str, payload: dict) -> None:
    try:
        r.publish(f"asset:{asset_id}:progress", json.dumps(payload))
    except Exception as exc:
        logger.warning("redis_publish_failed", asset_id=asset_id, error=str(exc))


def _publish(topic: str, payload: dict) -> None:
    payload = with_event_fields(payload)

    async def _inner():
        from aiokafka import AIOKafkaProducer

        producer = AIOKafkaProducer(
            **connection(
                settings.kafka_bootstrap_servers,
                settings.kafka_username,
                settings.kafka_password,
            )
        )
        await producer.start()
        try:
            await producer.send_and_wait(
                topic, json.dumps(payload).encode(), key=event_key(topic, payload)
            )
        finally:
            await producer.stop()

    try:
        asyncio.run(_inner())
    except Exception as exc:
        # Queue it in the outbox; asset-svc's producer sends it once Kafka is
        # back (kafka/producer.py, TAD RISK-14).
        logger.warning("kafka_send_failed", topic=topic, error=str(exc))
        now = datetime.now(UTC)
        try:
            _get_db().event_outbox.insert_one(
                {
                    "topic": topic,
                    "payload": payload,
                    "created_at": now,
                    "next_attempt_at": now,
                    "attempts": 0,
                }
            )
        except Exception as db_exc:
            logger.error("kafka_publish_failed", topic=topic, error=str(db_exc))


# What the uploader reads; FFmpeg's own words go to the log.
FAILED = (
    "The video couldn't be converted. Save it as an MP4 (H.264) and upload it again."
)
TOO_LONG = "The video took too long to convert. Upload a shorter one."
BROKEN = "Something went wrong on our side. An editor can try it again."

BEAT = 60  # seconds between two signs of life


def _claim(db, asset_id: str, job: str) -> bool:
    """Whether this job converts the video. A video can be in the queue twice;
    the first job takes it, and one that comes later finds nothing to do. A job
    that was cut off and delivered again carries on."""
    return bool(
        db.assets.find_one_and_update(
            {
                "_id": asset_id,
                "$or": [
                    {"transcode_status": "pending"},
                    {"transcode_status": "processing", "transcode_job": job},
                ],
            },
            {
                "$set": {
                    "transcode_status": "processing",
                    "transcode_progress": 0,
                    "transcode_codec": "h264",
                    "transcode_job": job,
                    "transcode_beat_at": datetime.now(UTC),
                }
            },
            projection={"_id": 1},
        )
    )


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
    soft_time_limit=TIME_LIMIT,
    time_limit=TIME_LIMIT + 300,
)
def transcode_video(
    self: Task, asset_id: str, storage_path: str, uploaded_by: str | None = None
):
    db = _get_db()
    r = _get_redis()
    job = str(self.request.id)

    def update(fields: dict, done: bool = False) -> bool:
        """False when the video isn't this job's any more."""
        change: dict = {"$set": fields}
        if done:
            change["$unset"] = {"transcode_job": "", "transcode_beat_at": ""}
        return bool(
            db.assets.update_one(
                {"_id": asset_id, "transcode_job": job}, change
            ).matched_count
        )

    def failed(sentence: str) -> None:
        if not update(
            {
                "transcode_status": "failed",
                "transcode_progress": None,
                "error_message": sentence,
            },
            done=True,
        ):
            return
        _publish_progress(
            r, asset_id, {"status": "failed", "progress": None, "error": sentence}
        )
        _publish(
            "asset.failed",
            {"asset_id": asset_id, "uploaded_by": uploaded_by, "error": sentence},
        )

    last_pct = 0
    last_beat = time.monotonic()

    def progress(pct: int | None) -> None:
        nonlocal last_pct, last_beat
        fields: dict = {}
        if pct is not None and pct != last_pct:
            last_pct = fields["transcode_progress"] = pct
            _publish_progress(r, asset_id, {"status": "processing", "progress": pct})
        if fields or time.monotonic() - last_beat >= BEAT:
            last_beat = time.monotonic()
            update({**fields, "transcode_beat_at": datetime.now(UTC)})

    try:
        if not _claim(db, asset_id, job):
            logger.info("transcode_skipped", asset_id=asset_id)
            return
        _publish_progress(r, asset_id, {"status": "processing", "progress": 0})

        success, result = run_ffmpeg(asset_id, storage_path, progress)
        if not success:
            logger.warning("transcode_failed", asset_id=asset_id, ffmpeg=result)
            failed(FAILED)
            return

        # Extract thumbnail before registering — S3 backend deletes local copy on register
        update({"transcode_beat_at": datetime.now(UTC)})
        thumb_local = extract_thumbnail(result, asset_id)
        thumb_ref = None
        if thumb_local:
            try:
                thumb_ref = storage.register(
                    thumb_local, f"videos/thumbnails/{asset_id}.jpg"
                )
            except Exception as exc:
                logger.warning("Thumbnail register failed for %s: %s", asset_id, exc)

        stored_ref = storage.register(result, f"videos/transcoded/{asset_id}.mp4")

        ready = {
            "transcode_status": "ready",
            "transcode_progress": 100,
            "transcoded_path": stored_ref,
        }
        if thumb_ref:
            ready["thumbnail_path"] = thumb_ref
        if not update(ready, done=True):
            return
        _publish_progress(r, asset_id, {"status": "ready", "progress": 100})
        _publish(
            "asset.ready",
            {
                "asset_id": asset_id,
                "uploaded_by": uploaded_by,
                "transcoded_path": stored_ref,
            },
        )

    except SoftTimeLimitExceeded:
        logger.warning("transcode_too_long", asset_id=asset_id)
        failed(TOO_LONG)
    except Exception as exc:
        logger.error(
            "Transcode task crashed for asset %s: %s", asset_id, exc, exc_info=True
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
        # All retries exhausted — mark permanently failed
        try:
            failed(BROKEN)
        except Exception:
            pass
        raise
