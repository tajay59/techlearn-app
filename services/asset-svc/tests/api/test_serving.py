"""Fetching files: `/media/{id}` for everyone and `/api/v1/assets/{id}/serve`
for those signed in (Data Schema 8.2), from local storage and from a bucket."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from samples import (
    ASSETS,
    add_asset,
    content,
    mp4,
    one_page_pdf,
    opened,
    pdf,
    picture,
    purge,
    remove,
    to_trash,
)
from samples import uploaded as upload

from routers import assets as router

pytestmark = pytest.mark.asyncio


def damage(path: str) -> None:
    Path(path).write_bytes(b"no picture")


async def media(api, asset_id: str, variant: str | None = None, **headers):
    params = {"variant": variant} if variant else {}
    headers = {k.replace("_", "-"): v for k, v in headers.items()}
    return await api.get(f"/media/{asset_id}", params=params, headers=headers)


# ---------------------------------------------------------------- pictures


async def test_everyone_gets_a_pictures_web_copy_and_its_people_the_upload(
    api, db, tokens
):
    data = picture("PNG", (2400, 1200))
    author = tokens.user("author")
    asset_id = await upload(api, author, data, "a.png")
    doc = await db.assets.find_one({"_id": asset_id})
    for variant in (None, "optimized", "original", "nonsense"):
        r = await media(api, asset_id, variant)
        assert (r.status_code, r.headers["content-type"]) == (200, "image/webp")
        assert r.content == content(doc["optimized_path"])
        assert r.headers["cache-control"] == "public, max-age=31536000, immutable"
        assert r.headers["etag"] == f'"{asset_id}"'
        assert r.headers["x-content-type-options"] == "nosniff"
    r = await api.get(
        f"{ASSETS}/{asset_id}/serve?variant=original", headers=author.headers
    )
    assert (r.content, r.headers["content-type"]) == (data, "image/png")
    assert r.headers["cache-control"] == "private, max-age=31536000, immutable"


async def test_a_picture_without_a_web_copy_gets_one_when_asked_for(
    api, db, stored, tokens
):
    """A record from before the copies, or one whose copy was never made."""
    asset_id = await upload(api, tokens.user("author"), picture(size=(2400, 1200)))
    doc = await db.assets.find_one({"_id": asset_id})
    await db.assets.update_one({"_id": asset_id}, {"$set": {"optimized_path": None}})
    for variant in (None, "original"):
        r = await media(api, asset_id, variant)
        assert (r.status_code, r.headers["content-type"]) == (200, "image/webp")
        assert opened(r.content).size == (1920, 960)
    # Nothing to copy: then nothing, rather than the file as uploaded.
    damage(doc["storage_path"])
    await db.assets.update_one({"_id": asset_id}, {"$unset": {"sized_paths": ""}})
    assert (await media(api, asset_id, "original")).status_code == 404


async def test_a_pdfs_thumbnail(api, db, stored, tokens):
    author = tokens.user("author")
    for size, expected in (((200, 100), (400, 200)), ((100, 14000), (5, 800))):
        asset_id = await upload(api, author, one_page_pdf(*size), "a.pdf")
        r = await media(api, asset_id, "thumbnail")
        assert (r.status_code, r.headers["content-type"]) == (200, "image/webp")
        got = opened(r.content).size
        assert all(abs(a - b) <= 1 for a, b in zip(got, expected, strict=True)), got
        assert (await media(api, asset_id)).headers["content-type"] == "application/pdf"
    # One that can't be drawn is kept, without a thumbnail.
    asset_id = await upload(api, author, pdf(b"broken"), "b.pdf")
    assert (await db.assets.find_one({"_id": asset_id}))["thumbnail_path"] is None
    assert (await media(api, asset_id, "thumbnail")).status_code == 404
    assert (await media(api, asset_id)).status_code == 200


async def test_narrower_copies_are_made_once_on_request(
    api, db, stored, tokens, monkeypatch
):
    asset_id = await upload(api, tokens.user("author"), picture(size=(2400, 1200)))
    for variant, size in (("w640", (640, 320)), ("w960", (960, 480))):
        r = await media(api, asset_id, variant)
        assert (r.status_code, r.headers["content-type"]) == (200, "image/webp")
        assert opened(r.content).size == size
        assert r.headers["etag"] == f'"{asset_id}-{variant}"'
        assert f"assets/images/{variant}/{asset_id}.webp" in stored.all()
    made = (await db.assets.find_one({"_id": asset_id}))["sized_paths"]
    assert set(made) == {"w640", "w960"}

    resize, calls = router.resize_image, []

    def counted(*args):
        calls.append(args)
        return resize(*args)

    monkeypatch.setattr(router, "resize_image", counted)
    assert opened((await media(api, asset_id, "w640")).content).size == (640, 320)
    assert calls == []
    remove(made["w640"])  # lost, so made again
    assert opened((await media(api, asset_id, "w640")).content).size == (640, 320)
    assert len(calls) == 1


async def test_a_narrow_picture_is_not_enlarged(api, tokens):
    asset_id = await upload(api, tokens.user("author"), picture(size=(300, 100)))
    r = await media(api, asset_id, "w640")
    assert opened(r.content).size == (300, 100)


async def test_the_web_copy_stands_in_when_a_narrower_one_cannot_be_made(
    api, db, tokens, monkeypatch
):
    asset_id = await upload(api, tokens.user("author"), picture(size=(1000, 500)))

    def broken(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(router, "resize_image", broken)
    r = await media(api, asset_id, "w640")
    assert (r.status_code, opened(r.content).size) == (200, (1000, 500))
    assert "sized_paths" not in await db.assets.find_one({"_id": asset_id})


async def test_its_people_get_an_old_picture_without_a_web_copy_as_uploaded(
    api, db, tokens
):
    data, author = picture("GIF"), tokens.user("author")
    asset_id = await upload(api, author, data)
    await db.assets.update_one({"_id": asset_id}, {"$set": {"optimized_path": None}})
    r = await api.get(f"{ASSETS}/{asset_id}/serve", headers=author.headers)
    assert (r.content, r.headers["content-type"]) == (data, "image/gif")


# ---------------------------------------------------------------- videos and PDFs


async def test_readers_get_a_video_once_it_is_converted(api, db, stored, tokens):
    author = tokens.user("author")
    data = mp4(b"original")
    asset_id = await upload(api, author, data)
    await db.assets.update_one({"_id": asset_id}, {"$set": {"mime_type": "video/webm"}})
    r = await media(api, asset_id)
    assert (r.status_code, r.json()["detail"]) == (404, "The video isn't converted yet")
    assert "cache-control" not in r.headers
    # Its author gets it as uploaded, and no browser keeps that.
    r = await api.get(
        f"{ASSETS}/{asset_id}/serve",
        headers=author.headers | {"if-none-match": f'"{asset_id}"'},
    )
    assert (r.content, r.headers["content-type"]) == (data, "video/webm")
    assert r.headers["cache-control"] == "no-store"
    r = await media(api, asset_id, "thumbnail")
    assert (r.status_code, r.json()["detail"]) == (404, "Thumbnail not yet available")

    converted, still = stored.videos / "converted.mp4", stored.videos / "still.jpg"
    converted.write_bytes(b"converted")
    still.write_bytes(b"still")
    await db.assets.update_one(
        {"_id": asset_id},
        {"$set": {"transcoded_path": str(converted), "thumbnail_path": str(still)}},
    )
    r = await media(api, asset_id)
    assert (r.content, r.headers["content-type"]) == (b"converted", "video/mp4")
    r = await media(api, asset_id, "thumbnail")
    assert (r.content, r.headers["content-type"]) == (b"still", "image/jpeg")
    still.unlink()
    assert (await media(api, asset_id, "thumbnail")).status_code == 404


async def test_a_player_can_fetch_part_of_a_video(api, db, stored, tokens):
    data = mp4(bytes(range(256)) * 8)
    asset_id = await upload(api, tokens.user("author"), data)
    converted = stored.videos / "converted.mp4"
    converted.write_bytes(data)
    await db.assets.update_one(
        {"_id": asset_id}, {"$set": {"transcoded_path": str(converted)}}
    )
    size = len(data)
    r = await media(api, asset_id)
    assert r.headers["accept-ranges"] == "bytes"
    for asked, start, end in (
        ("bytes=100-199", 100, 200),
        ("bytes=2000-", 2000, size),
        ("bytes=-50", size - 50, size),
    ):
        r = await media(api, asset_id, Range=asked)
        assert (r.status_code, r.content) == (206, data[start:end]), asked
        assert r.headers["content-range"] == f"bytes {start}-{end - 1}/{size}"
    r = await media(api, asset_id, Range=f"bytes={size}-")
    assert r.status_code == 416


async def test_a_pdf_is_served_as_uploaded(api, tokens):
    asset_id = await upload(api, tokens.user("author"), pdf())
    r = await media(api, asset_id)
    assert (r.content, r.headers["content-type"]) == (pdf(), "application/pdf")


# ---------------------------------------------------------------- who, and what isn't there


async def test_a_copy_the_browser_has_is_not_sent_again(api, tokens):
    admin = tokens.user("admin")
    asset_id = await upload(api, admin, picture())
    own, narrow = f'"{asset_id}"', f'"{asset_id}-w640"'
    r = await media(api, asset_id, If_None_Match=own)
    assert (r.status_code, r.content, r.headers["etag"]) == (304, b"", own)
    r = await media(api, asset_id, "w640", If_None_Match=narrow)
    assert (r.status_code, r.headers["etag"]) == (304, narrow)
    # Each size is a copy of its own.
    assert (await media(api, asset_id, "w640", If_None_Match=own)).status_code == 200
    assert (await media(api, asset_id, If_None_Match='"other"')).status_code == 200

    await to_trash(api, asset_id, admin)
    assert (await media(api, asset_id, If_None_Match=own)).status_code == 404


async def test_signed_in_the_uploader_gets_the_same_file(api, tokens):
    author = tokens.user("author")
    asset_id = await upload(api, author, picture())
    r = await api.get(
        f"{ASSETS}/{asset_id}/serve?variant=original", headers=author.headers
    )
    assert (r.status_code, r.content) == (200, picture())


async def test_files_that_are_not_there(api, db, stored, tokens):
    assert (await media(api, "no-such-file")).status_code == 404

    doc = await add_asset(db, stored.assets)
    remove(doc["storage_path"])
    r = await media(api, doc["_id"])
    assert (r.status_code, r.json()["detail"]) == (404, "File not found")

    lost = await add_asset(db, stored.assets, asset_type="image")
    remove(lost["storage_path"])
    for variant in (None, "original", "w640"):
        assert (await media(api, lost["_id"], variant)).status_code == 404

    odd = await add_asset(db, stored.assets, asset_type="model")
    r = await media(api, odd["_id"])
    assert (r.status_code, r.json()["detail"]) == (415, "Unknown asset type")

    trashed = await add_asset(db, stored.assets, deleted_at=datetime.now(UTC))
    assert (await media(api, trashed["_id"])).status_code == 404


# ---------------------------------------------------------------- a bucket (S3, R2)


class FakeBucket:
    """The calls of boto3's S3 client that the service makes."""

    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def upload_fileobj(self, stream, _bucket, key):
        self.objects[key] = stream.read()
        stream.close()  # as boto3 does

    def head_object(self, Bucket, Key):
        return self.objects[Key]

    def delete_object(self, Bucket, Key):
        self.objects.pop(Key, None)

    def generate_presigned_url(self, _operation, Params, ExpiresIn):
        return f"https://bucket.example.com/{Params['Key']}?expires={ExpiresIn}"


@pytest.fixture
def bucket(monkeypatch):
    """Storage in a bucket instead of the local folders: (bucket, use a CDN)."""
    import boto3

    from storage.s3 import S3StorageBackend

    fake = FakeBucket()
    monkeypatch.setattr(boto3, "client", lambda *_args, **_kwargs: fake)

    def use(cdn: str | None = None) -> None:
        backend = S3StorageBackend(bucket="media", cdn_base_url=cdn)
        for module in (
            "routers.assets",
            "services.asset_service",
            "utils.storage_refs",
        ):
            monkeypatch.setattr(f"{module}.storage", backend)

    use()
    return fake, use


async def test_a_file_in_a_bucket(api, db, stored, tokens, bucket):
    fake, use = bucket
    admin = tokens.user("admin")
    asset_id = await upload(api, admin, pdf(), "sheet.pdf")
    key = f"pdfs/originals/{asset_id}.pdf"
    assert (fake.objects, stored.all()) == ({key: pdf()}, set())

    r = await media(api, asset_id)
    assert (r.status_code, r.headers["location"]) == (
        302,
        f"https://bucket.example.com/{key}?expires=3600",
    )
    use("https://cdn.example.com/")
    r = await media(api, asset_id)
    assert (r.status_code, r.headers["location"]) == (
        301,
        f"https://cdn.example.com/{key}",
    )

    await to_trash(api, asset_id, admin)
    assert (await media(api, asset_id)).status_code == 404
    await purge(api, asset_id, admin)
    assert fake.objects == {}
