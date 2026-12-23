"""Files to upload and ready-made assets for the API tests.

The videos and PDFs are only the first bytes of one, which is what decides a
file's type; no test converts them. `tail` makes the content, and so its hash,
differ from another sample's.
"""

import io
import uuid
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image, ImageColor

ASSETS = "/api/v1/assets"


def picture(fmt: str = "PNG", size: tuple[int, int] = (32, 24), colour="red") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, fmt)
    return out.getvalue()


def opened(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))


def content(path: str) -> bytes:
    return Path(path).read_bytes()


def remove(path: str) -> None:
    Path(path).unlink()


def mp4(tail: bytes = b"") -> bytes:
    return b"\0\0\0\x20ftypisom\0\0\x02\0isomiso2avc1mp41\0\0\0\x08free" + tail


def quicktime() -> bytes:
    return b"\0\0\0\x14ftypqt  \0\0\x02\0qt  \0\0\0\x08wide"


def avi() -> bytes:
    return b"RIFF\x24\0\0\0AVI LIST" + b"\0" * 40


def matroska(doctype: bytes) -> bytes:
    return (
        b"\x1a\x45\xdf\xa3\x93\x42\x82"
        + bytes([0x80 + len(doctype)])
        + doctype
        + b"\x42\x87\x81\x04"
        + b"\0" * 20
    )


def pdf(tail: bytes = b"") -> bytes:
    return b"%PDF-1.4\n1 0 obj<<>>endobj\n%%EOF\n" + tail


def one_page_pdf(width: int = 200, height: int = 100) -> bytes:
    """A real PDF: one blank page of this size."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] >>" % (width, height),
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + (
        b"xref\n0 4\n0000000000 65535 f \n%strailer\n<< /Size 4 /Root 1 0 R >>\n"
        b"startxref\n%d\n%%%%EOF\n" % (table, len(out))
    )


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


async def upload(api, user, data: bytes, name: str = "file.bin"):
    # The type the browser claims is wrong on purpose: it must not matter.
    return await api.post(
        ASSETS, files={"file": (name, data, "text/plain")}, headers=user.headers
    )


async def uploaded(api, user, data: bytes, name: str = "file.bin") -> str:
    r = await upload(api, user, data, name)
    assert r.status_code == 202, r.text
    return r.json()["asset_id"]


async def add_asset(db, folder: Path, owner: str = "someone", **fields) -> dict:
    """An asset as an upload leaves it, with a stored original, without
    uploading one. A field given as None is stored as None."""
    asset_id = str(uuid.uuid4())
    original = folder / "originals" / f"{asset_id}.pdf"
    original.parent.mkdir(parents=True, exist_ok=True)
    original.write_bytes(pdf(asset_id.encode()))
    doc = {
        "_id": asset_id,
        "original_name": "notes.pdf",
        "mime_type": "application/pdf",
        "asset_type": "pdf",
        "size_bytes": 100,
        "storage_path": str(original),
        "thumbnail_path": None,
        "optimized_path": None,
        "transcoded_path": None,
        "transcode_status": "n_a",
        "transcode_progress": None,
        "error_message": None,
        "uploaded_by": owner,
        "uploaded_at": datetime.now(UTC),
        "deleted_at": None,
        "deleted_by": None,
        "tags": [],
        "alt_text": "",
        **fields,
    }
    await db.assets.insert_one(doc)
    return doc


async def to_trash(api, asset_id: str, user) -> None:
    r = await api.delete(f"{ASSETS}/{asset_id}", headers=user.headers)
    assert r.status_code == 204, r.text


async def purge(api, asset_id: str, admin):
    return await api.delete(f"{ASSETS}/{asset_id}/permanent", headers=admin.headers)
