import re
import subprocess
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

import structlog

from config import settings

logger = structlog.get_logger()


def worker_status() -> dict[str, Any]:
    try:
        from celery_app import celery_app

        inspector = celery_app.control.inspect(timeout=1)
        active = inspector.active() or {}
        jobs = []
        for worker_tasks in active.values():
            for task in worker_tasks:
                args = task.get("args", [])
                asset_id = args[0] if args else "unknown"
                jobs.append({"asset_id": asset_id, "progress": None})
        return {"total": 4, "active": len(jobs), "jobs": jobs}
    except Exception:
        logger.warning("worker_status_failed", exc_info=True)
        return {"total": 4, "active": 0, "jobs": []}


def _probe_duration(input_path: str) -> float | None:
    try:
        result = subprocess.run(  # noqa: S603 - no shell; this service builds each path
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                input_path,
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return float(result.stdout.strip())
    except Exception:
        return None


# At most 1920 x 1080, or 1080 x 1920 for a film taken upright; never larger than
# it was. H.264 in 4:2:0 needs an even width and height.
_FIT = (
    "scale=w='if(gte(iw,ih),min(1920,iw),min(1080,iw))'"
    ":h='if(gte(iw,ih),min(1080,ih),min(1920,ih))'"
    ":force_original_aspect_ratio=decrease:force_divisible_by=2"
)


def run_ffmpeg(
    asset_id: str, input_path: str, progress_cb: Callable[[int | None], None]
) -> tuple[bool, str]:
    """Convert a video to an MP4 that every browser plays: (True, its path) or
    (False, FFmpeg's last lines). `progress_cb` is called about twice a second
    with the percentage done, None when the length isn't known.

    It is written under another name and renamed when it is whole, so a reader
    never gets half of it."""
    out_dir = Path(settings.videos_path) / "transcoded"
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = out_dir / f"{asset_id}.mp4"
    part = out_dir / f"{asset_id}.part.mp4"

    duration = _probe_duration(input_path)

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-loglevel",
        "error",
        "-i",
        input_path,
        # What a camera writes into a film: where and when it was taken
        "-map_metadata",
        "-1",
        "-map_metadata:s",
        "-1",
        "-c:v",
        "libx264",
        "-vf",
        _FIT,
        # Phones film in 10 bits and screens in 4:4:4, which browsers don't play
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "23",
        "-preset",
        "medium",
        "-profile:v",
        "main",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-ar",
        "44100",
        "-movflags",
        "+faststart",
        "-progress",
        "pipe:2",
        "-y",
        str(part),
    ]
    try:
        proc = subprocess.Popen(  # noqa: S603 - no shell; this service builds each path
            cmd,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
        )
    except FileNotFoundError:
        return False, "ffmpeg binary not found on this host"

    said: deque[str] = deque(maxlen=20)  # its errors, without the progress lines
    try:
        for line in proc.stderr or ():
            if not (m := re.match(r"(\w+)=(.*)", line)):
                said.append(line)
            elif m[1] == "out_time_ms":  # microseconds, or N/A at the start
                done = m[2].strip()
                progress_cb(
                    min(int(int(done) / 1_000_000 / duration * 100), 99)
                    if duration and done.isdecimal()
                    else None
                )
        proc.wait()
        if proc.returncode == 0:
            part.replace(output_path)
            return True, str(output_path)
        return False, "".join(said)[-1000:] or f"ffmpeg ended with {proc.returncode}"
    finally:  # also when the task's time is up
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        part.unlink(missing_ok=True)


def extract_thumbnail(input_path: str, asset_id: str) -> str | None:
    duration = _probe_duration(input_path)
    seek = (duration * 0.1) if duration else 1.0

    out_dir = Path(settings.videos_path) / "thumbnails"
    out_dir.mkdir(parents=True, exist_ok=True)
    thumb_path = str(out_dir / f"{asset_id}.jpg")

    cmd = [
        "ffmpeg",
        "-ss",
        str(seek),
        "-i",
        input_path,
        "-frames:v",
        "1",
        "-q:v",
        "3",
        "-y",
        thumb_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=30)  # noqa: S603 - no shell; this service builds each path
        if result.returncode == 0:
            return thumb_path
    except Exception as exc:
        logger.warning("Thumbnail extraction failed for %s: %s", asset_id, exc)
    return None
