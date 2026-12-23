"""Turn the web copies of photos uploaded before 0.13.0 upright.

A phone stores a photo as the sensor saw it and notes the rotation in the EXIF
data. The copies shown on pages used to drop that note without turning the
picture, so a photo taken upright lay on its side. New uploads are right since
0.13.0; this makes the copies of the older ones again, from the file as it was
uploaded, which is never changed.

Run it after deploying 0.13.0, from /opt/techlearn:

    docker exec -i -u 10001 techlearn-asset-svc python - < scripts/migrations/0003-photo-rotation.py
    docker exec -i -u 10001 techlearn-asset-svc python - --apply < scripts/migrations/0003-photo-rotation.py

Without --apply it only lists the photos it would turn. It leaves alone every
picture without a rotation, and every photo that is upright already, so it can be
run again at any time, also after it was stopped part way. The addresses of the
pictures stay the same: a browser that has seen a photo may keep showing its own
copy until its cache is cleared. With --apply it records itself in
`schema_migrations`.
"""

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402
from services.asset_service import UnreadablePicture, web_copies  # noqa: E402

NAME = "0003-photo-rotation"
ORIENTATION = 0x0112  # the EXIF field; 1 is upright, 2 to 8 are not


def _is_turned(original: Path) -> bool:
    """Whether the photo's EXIF data says that it must be turned or mirrored."""
    try:
        with Image.open(original) as img:
            return img.getexif().get(ORIENTATION) in range(2, 9)
    except Exception:  # no picture, or damaged EXIF data, which uploads ignore too
        return False


def _replace(path: Path, data: bytes) -> None:
    """In one step: browsers keep what they get for a year, so nobody may be
    given half a file."""
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    part.replace(path)


def turn_photos(db, apply: bool) -> dict[str, list[str]]:
    """The photos by what was (or would be) done, as "ID name"."""
    found: dict[str, list[str]] = {"turned": [], "upright": [], "skipped": []}
    images = {"asset_type": "image", "optimized_path": {"$nin": [None, ""]}}
    # Uploads of the same file share its copies: each copy is made once.
    for shared in db.assets.distinct("optimized_path", images):
        assets = list(db.assets.find({"optimized_path": shared}).sort("uploaded_at", 1))
        if not assets:
            continue  # deleted a moment ago
        first = assets[0]
        label = f"{first['_id']} {first.get('original_name', '')}"
        copy, original = Path(shared), Path(first.get("storage_path") or "")
        thumbnail = Path(first.get("thumbnail_path") or "")
        if not original.is_file() or not _is_turned(original):
            continue
        try:
            page, small, width, height = web_copies(str(original))
        except UnreadablePicture as exc:
            found["skipped"].append(f"{label}: {exc}")
            continue
        size = {
            "image_width": width,
            "image_height": height,
            "optimized_size_bytes": len(page),
        }
        if (
            copy.is_file()
            and copy.read_bytes() == page
            and all(a.get(k) == v for a in assets for k, v in size.items())
            and (not thumbnail.name or thumbnail.is_file())
            and (not thumbnail.name or thumbnail.read_bytes() == small)
        ):
            found["upright"].append(label)
            continue
        found["turned"].append(label)
        if not apply:
            continue
        # The sizes are written last: until then, a later run does it all again.
        if thumbnail.name:
            _replace(thumbnail, small)
        _replace(copy, page)
        for asset in assets:
            # The narrower copies are made again when next asked for.
            db.assets.update_one({"_id": asset["_id"]}, {"$unset": {"sized_paths": ""}})
            for path in (asset.get("sized_paths") or {}).values():
                if path:
                    Path(path).unlink(missing_ok=True)
        done = db.assets.update_many({"optimized_path": shared}, {"$set": size})
        if not done.matched_count:  # deleted for good meanwhile: leave no files
            for path in (copy, thumbnail):
                if path.name:
                    path.unlink(missing_ok=True)
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="turn them (default: only list them)"
    )
    args = parser.parse_args(argv)
    if settings.storage_backend != "local":
        print("Only for files on the server's own disk (STORAGE_BACKEND=local).")
        return 1
    if os.geteuid() == 0:
        print("Run it as the service's own user: docker exec -i -u 10001 ...")
        return 1
    with MongoClient(settings.mongo_uri) as client:
        db = client[settings.mongo_db_name]
        found = turn_photos(db, args.apply)
        if args.apply:
            db.schema_migrations.update_one(
                {"_id": NAME},
                {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
                upsert=True,
            )

    act = "turned" if args.apply else "would turn"
    for label in found["turned"]:
        print(f"  {act}: {label}")
    for label in found["skipped"]:
        print(f"  can't be read, left as it is: {label}")
    print(f"  {len(found['turned'])} {act}, {len(found['upright'])} upright already")
    if args.apply:
        print("Done.")
    else:
        print("Nothing changed. Run again with --apply to turn them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
