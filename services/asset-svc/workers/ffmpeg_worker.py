import re
import subprocess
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


def run_ffmpeg(asset_id: str, input_path: str, progress_cb=None) -> tuple[bool, str]:
    out_dir = Path(settings.videos_path) / "transcoded"
    out_dir.mkdir(parents=True, exist_ok=True)
    output_path = str(out_dir / f"{asset_id}.mp4")

    duration = _probe_duration(input_path)

    cmd = [
        "ffmpeg",
        "-i",
        input_path,
        "-c:v",
        "libx264",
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
        output_path,
    ]
    try:
        proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True)  # noqa: S603 - no shell; this service builds each path
    except FileNotFoundError:
        return False, "ffmpeg binary not found on this host"

    time_re = re.compile(r"out_time_ms=(\d+)")
    last_pct = 0

    for line in proc.stderr:
        if duration and progress_cb:
            m = time_re.search(line)
            if m:
                elapsed_s = int(m.group(1)) / 1_000_000
                pct = min(int(elapsed_s / duration * 100), 99)
                if pct != last_pct:
                    last_pct = pct
                    progress_cb(asset_id, pct)

    proc.wait()

    if proc.returncode == 0:
        return True, output_path
    stderr_tail = ""
    if proc.stderr:
        try:
            stderr_tail = proc.stderr.read()[-1000:]
        except Exception:
            pass
    return False, stderr_tail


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
