from datetime import UTC, datetime, timedelta

import pymongo
import structlog

from celery_app import celery_app
from config import settings
from techlearn_common.audit import record_sync
from utils.storage_refs import delete_asset_files_sync

logger = structlog.get_logger()


def _get_db():
    client = pymongo.MongoClient(settings.mongo_uri)
    return client[settings.mongo_db_name]


@celery_app.task
def purge_trash():
    db = _get_db()
    cutoff = datetime.now(UTC) - timedelta(days=7)
    assets = list(db.assets.find({"deleted_at": {"$lt": cutoff}}))

    for asset in assets:
        asset_id = asset["_id"]
        # Document first, then the files no other asset holds (DATA-1).
        if db.assets.delete_one({"_id": asset_id}).deleted_count:
            record_sync(db, None, "asset.purge", asset_id)
        db.asset_refs.delete_many({"asset_id": asset_id})
        delete_asset_files_sync(db, asset)

    logger.info("Trash purge: removed %d assets", len(assets))


@celery_app.task
def recover_stuck_pending():
    db = _get_db()
    cutoff = datetime.now(UTC) - timedelta(minutes=15)
    stuck = list(
        db.assets.find(
            {
                "transcode_status": "pending",
                "uploaded_at": {"$lt": cutoff},
            }
        )
    )
    for asset in stuck:
        from workers.transcode_task import transcode_video

        uploader = asset.get("uploaded_by")
        transcode_video.delay(
            asset["_id"], asset["storage_path"], str(uploader) if uploader else None
        )
    if stuck:
        logger.info("recover_stuck_pending: re-queued %d stuck transcodes", len(stuck))
