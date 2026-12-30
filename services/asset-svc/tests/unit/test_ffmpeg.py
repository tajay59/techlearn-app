"""Converting real clips with the real FFmpeg: what phones and screen recorders
make, which browsers can't play as it is."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from workers import ffmpeg_worker
from workers.ffmpeg_worker import run_ffmpeg

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs FFmpeg")


def clip(path: Path, *options: str, size: str = "320x240", seconds: int = 1) -> str:
    subprocess.run(  # noqa: S603
        [  # noqa: S607
            *("ffmpeg", "-loglevel", "error", "-f", "lavfi"),
            *("-i", f"testsrc2=size={size}:rate=10:duration={seconds}"),
            *("-f", "lavfi", "-i", f"sine=duration={seconds}"),
            *(*options, str(path)),
        ],
        check=True,
    )
    return str(path)


def probe(path: str) -> tuple[dict, dict]:
    """(the picture's stream, the whole answer)"""
    out = subprocess.run(  # noqa: S603
        [  # noqa: S607
            *("ffprobe", "-v", "error", "-of", "json", "-show_streams"),
            *("-show_format", path),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    told = json.loads(out)
    return next(s for s in told["streams"] if s["codec_type"] == "video"), told


X264 = ("-c:v", "libx264", "-preset", "ultrafast")


@pytest.mark.parametrize(
    ("options", "size", "becomes"),
    [
        ((*X264, "-pix_fmt", "yuv420p10le"), "320x240", (320, 240)),
        ((*X264, "-pix_fmt", "yuv444p"), "321x241", (320, 240)),
        ((*X264, "-pix_fmt", "yuv420p"), "2560x1440", (1920, 1080)),
        ((*X264, "-pix_fmt", "yuv420p"), "1440x2560", (1080, 1920)),
        ((*X264, "-pix_fmt", "yuv420p"), "1200x1200", (1080, 1080)),
    ],
    ids=["10 bits", "4:4:4, odd size", "large", "large, upright", "square"],
)
def test_it_becomes_what_browsers_play(tmp_path, options, size, becomes):
    source = clip(tmp_path / "in.mp4", *options, size=size)
    ok, path = run_ffmpeg("a1", source, lambda _pct: None)
    assert ok, path
    video, _ = probe(path)
    assert (video["codec_name"], video["pix_fmt"]) == ("h264", "yuv420p")
    assert (video["width"], video["height"]) == becomes


def test_where_and_when_it_was_filmed_is_left_out(tmp_path):
    source = clip(
        tmp_path / "in.mp4",
        *(*X264, "-metadata", "location=+13.1000-059.6000/"),
        *("-metadata", "creation_time=2026-12-01T10:00:00Z"),
        *("-metadata:s:v", "creation_time=2026-12-01T10:00:00Z"),
        *("-metadata", "title=At home"),
    )
    assert "+13.1" in json.dumps(probe(source)[1])
    ok, path = run_ffmpeg("a1", source, lambda _pct: None)
    assert ok, path
    told = json.dumps(probe(path)[1])
    for word in ("+13.1", "2026-12-01", "At home"):
        assert word not in told


def test_a_video_that_cannot_be_converted_says_why_and_leaves_nothing(
    tmp_path, stored, monkeypatch
):
    broken = tmp_path / "in.mp4"
    broken.write_bytes(b"no video")
    ok, said = run_ffmpeg("a1", str(broken), lambda _pct: None)
    assert not ok
    assert "Invalid data" in said
    assert "progress=" not in said
    assert stored.all() == set()


def test_readers_keep_the_old_file_until_the_new_one_is_whole(tmp_path, stored):
    live = stored.videos / "transcoded" / "a1.mp4"
    live.parent.mkdir(parents=True)
    live.write_bytes(b"the old one")
    seen = []
    source = clip(tmp_path / "in.mp4", *X264, seconds=3)

    def progress(pct):
        seen.append(pct)
        assert live.read_bytes() == b"the old one"

    assert run_ffmpeg("a1", source, progress) == (True, str(live))
    assert seen
    assert live.read_bytes() != b"the old one"

    def out_of_time(_pct):
        raise TimeoutError

    whole = live.read_bytes()
    with pytest.raises(TimeoutError):
        run_ffmpeg("a1", source, out_of_time)
    assert live.read_bytes() == whole
    assert [p.name for p in live.parent.iterdir()] == ["a1.mp4"]


def test_without_ffmpeg_it_says_so(tmp_path, monkeypatch):
    def missing(*_args, **_kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(ffmpeg_worker.subprocess, "Popen", missing)
    ok, said = run_ffmpeg("a1", str(tmp_path / "in.mp4"), lambda _pct: None)
    assert (ok, "not found" in said) == (False, True)
