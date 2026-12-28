import asyncio
import json
from datetime import UTC

import pymongo
import redis as sync_redis
import structlog
from celery import Task

from celery_app import celery_app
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
        from datetime import datetime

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


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
)
def transcode_video(
    self: Task, asset_id: str, storage_path: str, uploaded_by: str | None = None
):
    db = _get_db()
    r = _get_redis()

    try:
        db.assets.update_one(
            {"_id": asset_id},
            {
                "$set": {
                    "transcode_status": "processing",
                    "transcode_progress": 0,
                    "transcode_codec": "h264",
                }
            },
        )
        _publish_progress(r, asset_id, {"status": "processing", "progress": 0})

        def _progress_cb(aid: str, pct: int):
            db.assets.update_one(
                {"_id": aid},
                {
                    "$set": {
                        "transcode_status": "processing",
                        "transcode_progress": pct,
                        "transcode_codec": "h264",
                    }
                },
            )
            _publish_progress(r, aid, {"status": "processing", "progress": pct})

        success, result = run_ffmpeg(asset_id, storage_path, progress_cb=_progress_cb)

        if success:
            # Extract thumbnail before registering — S3 backend deletes local copy on register
            thumb_local = extract_thumbnail(result, asset_id)
            thumb_ref = None
            if thumb_local:
                try:
                    thumb_ref = storage.register(
                        thumb_local, f"videos/thumbnails/{asset_id}.jpg"
                    )
                except Exception as exc:
                    logger.warning(
                        "Thumbnail register failed for %s: %s", asset_id, exc
                    )

            stored_ref = storage.register(result, f"videos/transcoded/{asset_id}.mp4")

            update = {
                "transcode_status": "ready",
                "transcode_progress": 100,
                "transcoded_path": stored_ref,
            }
            if thumb_ref:
                update["thumbnail_path"] = thumb_ref

            db.assets.update_one({"_id": asset_id}, {"$set": update})
            _publish_progress(r, asset_id, {"status": "ready", "progress": 100})
            _publish(
                "asset.ready",
                {
                    "asset_id": asset_id,
                    "uploaded_by": uploaded_by,
                    "transcoded_path": stored_ref,
                },
            )
        else:
            db.assets.update_one(
                {"_id": asset_id},
                {
                    "$set": {
                        "transcode_status": "failed",
                        "transcode_progress": None,
                        "error_message": result,
                    }
                },
            )
            _publish_progress(
                r, asset_id, {"status": "failed", "progress": None, "error": result}
            )
            _publish(
                "asset.failed",
                {"asset_id": asset_id, "uploaded_by": uploaded_by, "error": result},
            )

    except Exception as exc:
        logger.error(
            "Transcode task crashed for asset %s: %s", asset_id, exc, exc_info=True
        )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc) from exc
        # All retries exhausted — mark permanently failed
        try:
            db.assets.update_one(
                {"_id": asset_id},
                {
                    "$set": {
                        "transcode_status": "failed",
                        "transcode_progress": None,
                        "error_message": str(exc),
                    }
                },
            )
        except Exception:
            pass
        raise
