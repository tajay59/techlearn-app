"""What may be uploaded and what an upload stores (PRD MED-1, MED-2, MED-5;
Data Schema 5.9), with a real MongoDB and Redis, a temporary folder as storage
and a fake Kafka.

A test that carries out all of a catalogued case names it
(docs/testing/cases/media.md).
"""

import asyncio
import errno
import hashlib
import io
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from PIL import Image, ImageColor
from samples import (
    ASSETS,
    avi,
    content,
    matroska,
    mp4,
    opened,
    pdf,
    picture,
    quicktime,
    upload,
    uploaded,
)

from config import settings
from db.redis import get_redis
from techlearn_common.testing import own_fields
from workers.purge_task import recover_stuck_pending
from workers.transcode_task import transcode_video

pytestmark = pytest.mark.asyncio

GB = 1024**3


async def nothing_was_added(db, stored, kafka_events, jobs) -> None:
    assert await db.assets.count_documents({}) == 0
    assert (stored.all(), kafka_events.events, jobs) == (set(), [], [])


# ---------------------------------------------------------------- what is stored


async def test_a_picture_is_stored_with_a_web_copy_and_a_thumbnail(
    api, db, stored, kafka_events, tokens, jobs
):
    author = tokens.user("author")
    data = picture("JPEG", (3000, 1500))
    r = await upload(api, author, data, "Bench Photo.JPG")

    assert r.status_code == 202
    asset_id = r.json()["asset_id"]
    assert r.json() == {
        "asset_id": asset_id,
        "public_url": f"/media/{asset_id}",
        "status": "n_a",
    }
    assert stored.all() == {
        f"assets/images/originals/{asset_id}.jpg",
        f"assets/images/optimized/{asset_id}.webp",
        f"assets/images/thumbnails/{asset_id}.webp",
    }
    doc = await db.assets.find_one({"_id": asset_id})
    assert content(doc["storage_path"]) == data
    web = content(doc["optimized_path"])
    assert (opened(web).format, opened(web).size) == ("WEBP", (1920, 960))
    assert opened(content(doc["thumbnail_path"])).size == (200, 100)
    assert {
        k: doc[k]
        for k in (
            "original_name",
            "mime_type",
            "asset_type",
            "size_bytes",
            "optimized_size_bytes",
            "image_width",
            "image_height",
            "uploaded_by",
            "content_hash",
            "deleted_at",
        )
    } == {
        "original_name": "Bench Photo.JPG",
        "mime_type": "image/jpeg",
        "asset_type": "image",
        "size_bytes": len(data),
        "optimized_size_bytes": len(web),
        "image_width": 1920,
        "image_height": 960,
        "uploaded_by": author.id,
        "content_hash": hashlib.sha256(data).hexdigest(),
        "deleted_at": None,
    }
    assert kafka_events.events == [
        (
            "asset.uploaded",
            {"asset_id": asset_id, "asset_type": "image", "uploaded_by": author.id},
        )
    ]
    assert jobs == []


async def test_a_video_is_stored_and_queued_for_conversion(
    api, db, stored, kafka_events, tokens, jobs
):
    author = tokens.user("author")
    r = await upload(api, author, mp4(), "demo.mp4")

    asset_id = r.json()["asset_id"]
    assert (r.status_code, r.json()["status"]) == (202, "pending")
    assert stored.all() == {f"videos/videos/originals/{asset_id}.mp4"}
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["asset_type"], doc["transcode_status"]) == ("video", "pending")
    assert jobs == [(asset_id, doc["storage_path"], author.id)]
    assert kafka_events.payloads("asset.uploaded") == [
        {"asset_id": asset_id, "asset_type": "video", "uploaded_by": author.id}
    ]


async def test_a_pdf_is_stored_as_it_is(api, db, stored, tokens, jobs):
    data = pdf()
    asset_id = await uploaded(api, tokens.user("author"), data, "sheet.pdf")
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["asset_type"], doc["transcode_status"]) == ("pdf", "n_a")
    assert content(doc["storage_path"]) == data
    assert f"assets/pdfs/originals/{asset_id}.pdf" in stored.all()
    assert jobs == []


async def test_the_web_copy_keeps_transparency_and_drops_the_cameras_details(
    api, db, tokens
):
    author = tokens.user("author")
    out = io.BytesIO()
    Image.new("RGBA", (20, 20), (255, 0, 0, 0)).save(out, "PNG")
    clear = await uploaded(api, author, out.getvalue())
    exif = Image.Exif()
    exif[0x010F] = "A camera"
    out = io.BytesIO()
    Image.new("RGB", (20, 20)).save(out, "JPEG", exif=exif)
    assert opened(out.getvalue()).getexif()[0x010F] == "A camera"
    photo = await uploaded(api, author, out.getvalue())

    docs = {d["_id"]: d async for d in db.assets.find({})}
    web = opened(content(docs[clear]["optimized_path"]))
    assert web.getchannel("A").getextrema() == (0, 0)
    for copy in ("optimized_path", "thumbnail_path"):
        assert not opened(content(docs[photo][copy])).getexif()


FLIP = Image.Transpose
# How a camera stores an upright picture, by the EXIF mark that says so.
STORED = {
    1: None,
    2: FLIP.FLIP_LEFT_RIGHT,
    3: FLIP.ROTATE_180,
    4: FLIP.FLIP_TOP_BOTTOM,
    5: FLIP.TRANSPOSE,
    6: FLIP.ROTATE_90,
    7: FLIP.TRANSVERSE,
    8: FLIP.ROTATE_270,
}
CORNERS = {(0, 0): "red", (1, 0): "lime", (0, 1): "blue", (1, 1): "white"}


def photo(mark: int, fmt: str = "JPEG") -> bytes:
    """96 by 48 when upright, with a colour in each corner."""
    upright = Image.new("RGB", (96, 48))
    for (x, y), colour in CORNERS.items():
        upright.paste(colour, (x * 48, y * 24, x * 48 + 48, y * 24 + 24))
    stored = upright.transpose(STORED[mark]) if STORED[mark] is not None else upright
    exif = Image.Exif()
    exif[0x0112] = mark
    out = io.BytesIO()
    stored.save(out, fmt, exif=exif)
    return out.getvalue()


def assert_upright(copy: Image.Image) -> None:
    assert copy.width == 2 * copy.height
    for (x, y), colour in CORNERS.items():
        at = (copy.width * (1 + 2 * x) // 4, copy.height * (1 + 2 * y) // 4)
        got, wanted = copy.convert("RGB").getpixel(at), ImageColor.getrgb(colour)
        assert isinstance(got, tuple)
        assert all(abs(g - w) < 40 for g, w in zip(got, wanted, strict=True)), (x, y)


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP"])
@pytest.mark.parametrize("mark", STORED)
async def test_a_photo_is_shown_the_way_it_was_taken(api, db, tokens, mark, fmt):
    asset_id = await uploaded(api, tokens.user("author"), photo(mark, fmt))
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["image_width"], doc["image_height"]) == (96, 48)
    for copy in ("optimized_path", "thumbnail_path"):
        assert_upright(opened(content(doc[copy])))
    # Also when its web copy is only made now, from the file as uploaded.
    await db.assets.update_one({"_id": asset_id}, {"$set": {"optimized_path": None}})
    r = await api.get(f"/media/{asset_id}")
    assert r.status_code == 200
    assert_upright(opened(r.content))


@pytest.mark.parametrize("junk", [b"Exif\0\0junk", b"Exif\0\0MM\0*\xff\xff\xff\xff"])
async def test_a_photo_with_damaged_exif_data_is_still_accepted(api, db, tokens, junk):
    out = io.BytesIO()
    Image.new("RGB", (96, 48)).save(out, "JPEG", exif=junk)
    asset_id = await uploaded(api, tokens.user("author"), out.getvalue())
    doc = await db.assets.find_one({"_id": asset_id})
    assert (doc["image_width"], doc["image_height"]) == (96, 48)


async def test_a_file_larger_than_the_memory_buffer_is_stored_whole(
    api, db, tokens, monkeypatch
):
    monkeypatch.setattr("routers.assets._SPOOL_MAX", 1024)
    data = pdf(bytes(range(256)) * 1024)
    asset_id = await uploaded(api, tokens.user("author"), data)
    doc = await db.assets.find_one({"_id": asset_id})
    assert content(doc["storage_path"]) == data
    assert doc["size_bytes"] == len(data)


async def test_public_addresses_use_the_cdn_when_there_is_one(api, tokens, monkeypatch):
    monkeypatch.setattr(settings, "cdn_base_url", "https://cdn.example.com/")
    r = await upload(api, tokens.user("author"), pdf())
    assert r.json()["public_url"] == f"https://cdn.example.com/{r.json()['asset_id']}"


# ---------------------------------------------------------------- types, by content


async def test_the_content_decides_the_type_not_the_name(
    api, db, stored, kafka_events, tokens, jobs
):
    """TC-MED-02"""
    author = tokens.user("author")
    refused = {
        "drawing.svg": b'<svg xmlns="http://www.w3.org/2000/svg"><circle r="5"/></svg>',
        "files.zip": b"PK\x03\x04\x14\0\0\0\0\0" + b"\0" * 30,
        "notes.png": b"This is only text.\n",
        "page.pdf": b"<!doctype html><html><body>Hello</body></html>",
        "empty.png": b"",
    }
    for name, data in refused.items():
        r = await upload(api, author, data, name)
        assert (r.status_code, r.json()["detail"]) == (415, "Unsupported file type"), (
            name
        )
    listed = await api.get(ASSETS, headers=author.headers)
    assert listed.json()["items"] == []
    await nothing_was_added(db, stored, kafka_events, jobs)

    allowed = {
        "image/jpeg": picture("JPEG"),
        "image/png": picture("PNG"),
        "image/gif": picture("GIF"),
        "image/webp": picture("WEBP"),
        "video/mp4": mp4(),
        "video/quicktime": quicktime(),
        "video/x-msvideo": avi(),
        "video/x-matroska": matroska(b"matroska"),
        "video/webm": matroska(b"webm"),
        "application/pdf": pdf(),
    }
    for mime, data in allowed.items():
        asset_id = await uploaded(api, author, data, "misleading.txt")
        doc = await db.assets.find_one({"_id": asset_id})
        assert doc["mime_type"] == mime


@pytest.mark.parametrize(
    ("sent", "kept", "extension"),
    [
        ("../../etc/passwd.png", "passwd.png", ".png"),
        ("..hidden.PNG", "hidden.PNG", ".png"),
        ("no extension", "no extension", ""),
        ("a." + "x" * 250, "a." + "x" * 250, "." + "x" * 15),
    ],
)
async def test_the_name_sent_never_decides_where_a_file_goes(
    api, db, stored, tokens, sent, kept, extension
):
    asset_id = await uploaded(api, tokens.user("author"), picture(), sent)
    doc = await db.assets.find_one({"_id": asset_id})
    assert doc["original_name"] == kept
    assert f"assets/images/originals/{asset_id}{extension}" in stored.all()


# ---------------------------------------------------------------- pictures that can't be read


async def test_a_damaged_picture_is_refused_and_leaves_nothing(
    api, db, stored, kafka_events, tokens, jobs
):
    whole = picture("JPEG", (400, 400))
    for data in (whole[: len(whole) // 2], b"GIF89a\x01\0\x01\0not a picture"):
        r = await upload(api, tokens.user("author"), data, "photo.jpg")
        assert (r.status_code, r.json()["detail"]) == (
            415,
            "This picture can't be read; it may be damaged or too large",
        )
    await nothing_was_added(db, stored, kafka_events, jobs)


async def test_a_picture_with_too_many_pixels_is_refused(
    api, db, stored, kafka_events, tokens, jobs, monkeypatch
):
    """A photo may have more: a JPEG needs less memory for each pixel."""
    author = tokens.user("author")
    monkeypatch.setattr("services.asset_service.MAX_PIXELS", 1000)
    monkeypatch.setattr("services.asset_service.MAX_PIXELS_JPEG", 2000)
    for fmt, size in (("PNG", (40, 26)), ("WEBP", (40, 26)), ("JPEG", (40, 51))):
        r = await upload(api, author, picture(fmt, size))
        assert r.status_code == 415
    await nothing_was_added(db, stored, kafka_events, jobs)
    for fmt, size in (("PNG", (40, 25)), ("JPEG", (40, 50))):
        assert (await upload(api, author, picture(fmt, size))).status_code == 202


@pytest.mark.parametrize(
    "size", [(6000, 3000), (3000, 6000), (2500, 2000), (20000, 90)]
)
async def test_a_large_photo_keeps_its_shape(api, db, tokens, size):
    asset_id = await uploaded(api, tokens.user("author"), picture("JPEG", size))
    doc = await db.assets.find_one({"_id": asset_id})
    web = opened(content(doc["optimized_path"]))
    scale = 1920 / max(size)
    assert web.size == (doc["image_width"], doc["image_height"])
    for got, whole in zip(web.size, size, strict=True):
        assert abs(got - whole * scale) <= 1


# ---------------------------------------------------------------- sizes and quotas


async def test_a_video_over_the_size_limit(
    api, db, stored, kafka_events, tokens, jobs, monkeypatch
):
    """TC-MED-05"""
    monkeypatch.setattr(settings, "video_max_upload_mb", 1)
    author = tokens.user("author")
    mb = 1024 * 1024
    at_the_limit = mp4(b"\0" * (mb - len(mp4())))

    r = await upload(api, author, at_the_limit + b"\0", "long.mp4")
    assert (r.status_code, r.json()["detail"]) == (413, "File exceeds 1MB limit")
    await nothing_was_added(db, stored, kafka_events, jobs)

    assert (await upload(api, author, at_the_limit, "long.mp4")).status_code == 202


async def test_uploads_stop_at_the_platform_quota(
    api, db, stored, kafka_events, tokens, jobs, monkeypatch
):
    data = pdf()
    monkeypatch.setattr(settings, "storage_quota_gb", (len(data) - 1) / GB)
    for role in ("author", "admin"):
        r = await upload(api, tokens.user(role), data)
        assert (r.status_code, r.json()["detail"]) == (507, "Storage quota exceeded")
    await nothing_was_added(db, stored, kafka_events, jobs)

    monkeypatch.setattr(settings, "storage_quota_gb", len(data) / GB)
    assert (await upload(api, tokens.user("author"), data)).status_code == 202


async def test_each_uploader_but_an_admin_has_a_quota_of_their_own(
    api, db, tokens, monkeypatch
):
    size = len(pdf(b"1"))
    monkeypatch.setattr(settings, "storage_quota_per_user_gb", 2 * size / GB)
    author, colleague, admin = (tokens.user(r) for r in ("author", "editor", "admin"))
    for tail in (b"1", b"2"):
        assert (await upload(api, author, pdf(tail))).status_code == 202
    r = await upload(api, author, pdf(b"3"))
    assert r.status_code == 507
    assert r.json()["detail"].startswith("Your storage quota")
    assert await db.assets.count_documents({"uploaded_by": author.id}) == 2

    assert (await upload(api, colleague, pdf(b"4"))).status_code == 202
    for tail in (b"5", b"6", b"7"):
        assert (await upload(api, admin, pdf(tail))).status_code == 202

    monkeypatch.setattr(settings, "storage_quota_per_user_gb", 0)  # off
    assert (await upload(api, author, pdf(b"8"))).status_code == 202


async def test_a_copy_of_a_stored_file_counts_against_the_quota(
    api, db, tokens, monkeypatch
):
    """Although it takes no extra space (Data Schema 5.9, DATA-21)."""
    monkeypatch.setattr(settings, "storage_quota_per_user_gb", 2 * len(pdf()) / GB)
    author = tokens.user("author")
    statuses = [(await upload(api, author, pdf())).status_code for _ in range(3)]
    assert statuses == [202, 202, 507]


async def test_files_in_the_trash_do_not_count_against_the_quota(
    api, db, tokens, monkeypatch
):
    monkeypatch.setattr(settings, "storage_quota_per_user_gb", len(pdf(b"1")) / GB)
    author = tokens.user("author")
    first = await uploaded(api, author, pdf(b"1"))
    assert (await upload(api, author, pdf(b"2"))).status_code == 507
    await api.delete(f"{ASSETS}/{first}", headers=tokens.user("editor").headers)
    await get_redis().flushdb()  # the sums are kept for a minute: a minute passes
    assert (await upload(api, author, pdf(b"2"))).status_code == 202


async def test_uploads_are_limited_to_20_a_minute_and_listing_does_not_count(
    api, tokens
):
    author, colleague = tokens.user("author"), tokens.user("author")
    for _ in range(20):
        assert (await api.get(ASSETS, headers=author.headers)).status_code == 200
    for _ in range(20):
        assert (await upload(api, author, b"text")).status_code == 415
    r = await upload(api, author, pdf())
    assert (r.status_code, r.headers["Retry-After"]) == (429, "60")
    assert (await upload(api, colleague, pdf())).status_code == 202


# ---------------------------------------------------------------- something fails half-way


async def test_a_full_disk_leaves_no_record_of_the_file(
    api, db, kafka_events, tokens, monkeypatch
):
    async def full(*_args):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr("routers.assets.save_file", full)
    for data in (picture(), mp4(), pdf()):
        with pytest.raises(OSError, match="No space left"):
            await upload(api, tokens.user("author"), data)
    assert await db.assets.count_documents({}) == 0
    assert kafka_events.events == []


@pytest.mark.parametrize("step", ["Image.open", "storage.save"])
async def test_a_failing_disk_is_not_blamed_on_the_picture(
    api, db, stored, kafka_events, tokens, jobs, monkeypatch, step
):
    def full(*_args):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(f"services.asset_service.{step}", full)
    with pytest.raises(OSError, match="No space left"):
        await upload(api, tokens.user("author"), picture())
    await nothing_was_added(db, stored, kafka_events, jobs)


async def test_with_kafka_down_the_upload_succeeds_and_its_event_waits(
    api, db, kafka_events, tokens
):
    kafka_events.down = True
    author = tokens.user("author")
    asset_id = await uploaded(api, author, pdf())
    queued = await db.event_outbox.find({}).to_list()
    assert [(e["topic"], own_fields(e["payload"])) for e in queued] == [
        (
            "asset.uploaded",
            {"asset_id": asset_id, "asset_type": "pdf", "uploaded_by": author.id},
        )
    ]


@pytest.mark.parametrize("failures", [2, 3])
async def test_an_event_that_cannot_be_published_never_fails_the_upload(
    api, db, tokens, monkeypatch, failures
):
    tries = []

    async def publish(topic, payload):
        tries.append(topic)
        if len(tries) <= failures:
            raise ConnectionError

    waits = []

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr("routers.assets.publish", publish)
    # Only this module's asyncio: everything else must really sleep.
    monkeypatch.setattr(
        "routers.assets.asyncio", SimpleNamespace(**{**vars(asyncio), "sleep": sleep})
    )
    r = await upload(api, tokens.user("author"), pdf())
    assert r.status_code == 202
    assert (tries, waits) == (["asset.uploaded"] * 3, [1, 2])
    assert await db.assets.count_documents({}) == 1


async def test_a_video_that_could_not_be_queued_is_picked_up_later(
    api, db, tokens, jobs, monkeypatch
):
    """The upload answers with an error, but the file isn't lost."""

    def broken(*_args):
        raise ConnectionError("the queue is down")

    author = tokens.user("author")
    with monkeypatch.context() as m:
        m.setattr(transcode_video, "delay", broken)
        with pytest.raises(ConnectionError):
            await upload(api, author, mp4())
    doc = await db.assets.find_one({})
    assert doc["transcode_status"] == "pending"

    await db.assets.update_one(
        {}, {"$set": {"uploaded_at": datetime.now(UTC) - timedelta(minutes=16)}}
    )
    recover_stuck_pending()
    assert jobs == [(doc["_id"], doc["storage_path"], author.id)]
