"""Go through the videos that were converted before this release.

A converted video now has only the picture and the sound, in a form that every
browser plays. Older copies can still have the camera's notes in them, such as
the time it was filmed, or colours that some browsers don't show; and some videos
could not be converted at all. New uploads need none of this.

- A copy with notes in it is written again without them. Picture and sound stay
  as they are, so this takes seconds.
- A copy that some browsers can't play, and a video that failed, goes in the
  queue again (within 15 minutes). Until it is done, readers get the copy there
  is.

Run it after the deploy, from /opt/techlearn:

    docker exec -i -u 10001 techlearn-asset-svc python - < scripts/migrations/0011-converted-videos.py
    docker exec -i -u 10001 techlearn-asset-svc python - --apply < scripts/migrations/0011-converted-videos.py

Without --apply it only lists them. It can be run again at any time, also after
it was stopped part way; a video that fails again is tried again then. The
addresses of the videos stay the same: a browser that has seen one may keep its
own copy until its cache is cleared. With --apply it records itself in
`schema_migrations`.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from pymongo import MongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402

NAME = "0011-converted-videos"
# What FFmpeg writes itself
OWN_TAGS = {
    *("major_brand", "minor_version", "compatible_brands", "encoder"),
    *("language", "handler_name", "vendor_id"),
}


def _look(video: Path) -> tuple[str | None, set[str]]:
    """(how its colours are stored, the notes in it); None if it can't be read"""
    done = subprocess.run(  # noqa: S603 - no shell; the path is the service's own
        [  # noqa: S607
            *("ffprobe", "-v", "error", "-of", "json"),
            *("-show_entries", "stream=codec_type,pix_fmt:stream_tags:format_tags"),
            str(video),
        ],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )
    told = json.loads(done.stdout or "{}")
    streams = told.get("streams", [])
    tags = set(told.get("format", {}).get("tags", {}))
    for stream in streams:
        tags |= set(stream.get("tags", {}))
    colours = [s.get("pix_fmt") for s in streams if s.get("codec_type") == "video"]
    return (colours[0] if colours else None), tags - OWN_TAGS


def _without_notes(video: Path) -> bool:
    """In one step, so that nobody is given half a file."""
    part = video.with_name(f"{video.stem}.part.mp4")
    try:
        done = subprocess.run(  # noqa: S603 - as above
            [  # noqa: S607
                *("ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(video)),
                *("-map_metadata", "-1", "-map_metadata:s", "-1", "-c", "copy"),
                *("-movflags", "+faststart", "-y", str(part)),
            ],
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=600,
        )
        if done.returncode:
            return False
        part.replace(video)
        return True
    finally:
        part.unlink(missing_ok=True)


def go_through(db, apply: bool) -> dict[str, list[str]]:
    """The videos by what was (or would be) done, as "ID name"."""
    found: dict[str, list[str]] = {"cleaned": [], "queued": [], "skipped": []}
    videos = {"asset_type": "video", "transcode_status": {"$in": ["ready", "failed"]}}
    for asset in list(db.assets.find(videos).sort("uploaded_at", 1)):
        label = f"{asset['_id']} {asset.get('original_name', '')}"
        copy = Path(asset.get("transcoded_path") or "")
        colours, notes = _look(copy) if copy.is_file() else (None, set())
        if asset["transcode_status"] == "failed" or colours != "yuv420p":
            if not Path(asset.get("storage_path") or "").is_file():
                found["skipped"].append(f"{label}: the uploaded file is missing")
                continue
            found["queued"].append(label)
            if apply:
                # recover_stuck_pending puts it in the queue
                db.assets.update_one(
                    {
                        "_id": asset["_id"],
                        "transcode_status": asset["transcode_status"],
                    },
                    {
                        "$set": {
                            "transcode_status": "pending",
                            "transcode_progress": None,
                            "error_message": None,
                        }
                    },
                )
        if notes:
            if apply and not _without_notes(copy):
                found["skipped"].append(f"{label}: can't be written again")
                continue
            found["cleaned"].append(label)
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument(
        "--apply", action="store_true", help="change them (default: only list them)"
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
        found = go_through(db, args.apply)
        if args.apply:
            db.schema_migrations.update_one(
                {"_id": NAME},
                {"$setOnInsert": {"applied_at": datetime.now(UTC)}},
                upsert=True,
            )

    would = "" if args.apply else "would be "
    for what in ("cleaned", "queued", "skipped"):
        for label in found[what]:
            print(f"  {'' if what == 'skipped' else would}{what}: {label}")
    print("  " + ", ".join(f"{len(v)} {k}" for k, v in found.items()))
    if args.apply:
        print("Done.")
    else:
        print("Nothing changed. Run again with --apply to change them.")
    return 1 if args.apply and found["skipped"] else 0


if __name__ == "__main__":
    sys.exit(main())
