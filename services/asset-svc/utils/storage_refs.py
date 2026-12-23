# pyright: strict
"""Deleting an asset's files.

A duplicate upload stores no new file: its asset document points at the same
files as the first upload (see the upload route). A file is therefore deleted
only when no other asset document, live or in the trash, still holds its path
(DATA-1). Delete the asset document first, then call one of these: two assets
purged one after the other then delete their shared files exactly once.

A crash between the two steps leaves files with no document (wasted space,
never lost data).
"""

import asyncio

import structlog
from pymongo.database import Database as SyncDatabase

from storage import storage
from techlearn_common.mongo import Database, Document

logger = structlog.get_logger()

PATH_FIELDS = ("storage_path", "optimized_path", "thumbnail_path", "transcoded_path")
_PROJECTION = {f: 1 for f in PATH_FIELDS}


def _paths(asset: Document) -> list[str]:
    # Narrower copies (sized_paths) are named after this asset's own ID, so no
    # other asset document holds them and they always go with it.
    sized_paths: Document = asset.get("sized_paths") or {}
    sized = [p for p in sized_paths.values() if p]
    return list(
        dict.fromkeys([*(p for f in PATH_FIELDS if (p := asset.get(f))), *sized])
    )


def _holders_query(asset: Document, paths: list[str]) -> Document:
    return {
        "_id": {"$ne": asset["_id"]},
        "$or": [{f: {"$in": paths}} for f in PATH_FIELDS],
    }


def _delete_unheld(asset_id: str, paths: list[str], held: set[str]) -> None:
    for path in paths:
        if path in held:
            continue
        try:
            storage.delete(path)
        except Exception as exc:
            logger.warning(
                "storage_delete_failed", asset_id=asset_id, path=path, error=str(exc)
            )
    kept = sum(1 for p in paths if p in held)
    if kept:
        logger.info(
            "storage_files_kept",
            asset_id=asset_id,
            kept=kept,
            reason="held by another asset",
        )


async def delete_asset_files(db: Database, asset: Document) -> None:
    """For the API (asynchronous PyMongo client)."""
    paths = _paths(asset)
    if not paths:
        return
    held: set[str] = set()
    async for doc in db.assets.find(_holders_query(asset, paths), _PROJECTION):
        held.update(p for f in PATH_FIELDS if (p := doc.get(f)))
    await asyncio.to_thread(_delete_unheld, asset["_id"], paths, held)


def delete_asset_files_sync(db: SyncDatabase[Document], asset: Document) -> None:
    """For Celery tasks (synchronous PyMongo client)."""
    paths = _paths(asset)
    if not paths:
        return
    held: set[str] = set()
    for doc in db.assets.find(_holders_query(asset, paths), _PROJECTION):
        held.update(p for f in PATH_FIELDS if (p := doc.get(f)))
    _delete_unheld(asset["_id"], paths, held)
