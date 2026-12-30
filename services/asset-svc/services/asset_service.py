import asyncio
import io
import os
import subprocess
import sys
from pathlib import Path
from typing import IO

import structlog
from PIL import Image, ImageOps

from storage import storage

logger = structlog.get_logger()

WEB_SIZE = (1920, 1920)  # the largest copy that pages show
# A small file can hold a picture that fills the memory once it is decoded: the
# container has 320 MB, and about 200 are free. A JPEG is decoded at a smaller
# size, so the photos of today's phones fit (50 million pixels, 80 MB). Other
# formats are decoded whole, at up to 10 bytes a pixel.
MAX_PIXELS = 20_000_000
MAX_PIXELS_JPEG = 51_000_000
PDF_SECONDS = 20  # to draw a PDF's first page


class UnreadablePicture(Exception):
    """The upload is no picture Pillow can read: damaged, or too many pixels."""


async def save_file(
    stream: IO[bytes], asset_id: str, original_name: str, subdir: str
) -> str:
    # Cut short: with the ID in front, a file name can't pass 255 bytes.
    ext = Path(original_name).suffix.lower()[:16]
    key = f"{subdir}/{asset_id}{ext}"
    # In a thread: this process also serves every picture and video on the site
    return await asyncio.to_thread(storage.save_stream, stream, key)


def _upright(img: Image.Image) -> Image.Image:
    """The picture turned the way its EXIF data says it was taken. A phone stores
    a photo as the sensor saw it, and the copies have no EXIF data to say so."""
    try:
        return ImageOps.exif_transpose(img)
    except Exception as exc:  # damaged EXIF data; the picture itself is fine
        logger.warning("image_orientation_unreadable", error=str(exc))
        return img


def _read_picture(stored_ref: str) -> Image.Image:
    """The picture at the size for pages, upright, without its EXIF data and
    colour profile. Made small straight away, as the full size is the most memory."""
    try:
        with Image.open(stored_ref) as img:
            limit = MAX_PIXELS_JPEG if img.format == "JPEG" else MAX_PIXELS
            if img.width * img.height > limit:
                raise UnreadablePicture("too many pixels")
            # Only a JPEG does something here: it is read at a half, a quarter or
            # an eighth of its size, as long as that is enough for a sharp copy.
            enough = 1.5 * max(WEB_SIZE) / max(img.size)
            img.draft(None, (int(img.width * enough), int(img.height * enough)))
            # Preserve transparency: P+transparency, RGBA, LA all map to RGBA.
            has_alpha = img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            )
            mode = "RGBA" if has_alpha else "RGB"
            small = img if img.mode == mode else img.convert(mode)
            small.thumbnail(WEB_SIZE, Image.LANCZOS)
            small.load()
            small = _upright(small)
            # Strip EXIF/metadata to avoid leaking location or device info.
            small.info.pop("exif", None)
            small.info.pop("icc_profile", None)
            return small.copy()
    except UnreadablePicture:
        raise
    except Exception as exc:
        # An error of the disk has a number, one of Pillow's about the content
        # hasn't, although some of them are OSErrors as well.
        if isinstance(exc, MemoryError) or getattr(exc, "errno", None) is not None:
            raise
        raise UnreadablePicture(str(exc)) from exc


def web_copies(original_stored_ref: str) -> tuple[bytes, bytes, int, int]:
    """The copy for pages and the thumbnail, as WebP, and the first one's width
    and height. Raises UnreadablePicture if the original can't be decoded."""
    opt = _read_picture(original_stored_ref)
    opt_io = io.BytesIO()
    opt.save(opt_io, "WEBP", quality=85, exif=b"")
    thumb = opt.copy()
    thumb.thumbnail((200, 200), Image.LANCZOS)
    thumb_io = io.BytesIO()
    thumb.save(thumb_io, "WEBP", quality=75, exif=b"")
    return opt_io.getvalue(), thumb_io.getvalue(), opt.width, opt.height


def optimise_image(
    original_stored_ref: str, asset_id: str
) -> tuple[str, str, int, int, int]:
    """Returns (optimized_stored_ref, thumbnail_stored_ref, optimized_size_bytes, width, height).

    Width/height are the dimensions of the optimised image (capped at 1920×1920).
    NOTE: PIL opens original_stored_ref as a filesystem path. This works with
    the local backend (stored_ref = absolute path). S3 deployments require a
    download step before calling this function.

    Raises UnreadablePicture if the original can't be decoded.
    """
    try:
        opt_data, thumb_data, width, height = web_copies(original_stored_ref)
        opt_ref = storage.save(opt_data, f"images/optimized/{asset_id}.webp")
        thumb_ref = storage.save(thumb_data, f"images/thumbnails/{asset_id}.webp")
        return opt_ref, thumb_ref, len(opt_data), width, height
    except UnreadablePicture:
        raise  # the upload is refused; nothing went wrong here
    except Exception as exc:
        logger.error("Image optimisation failed for %s: %s", asset_id, exc)
        raise


def resize_image(source_ref: str, asset_id: str, variant: str, width: int) -> str:
    """A copy of a picture at most ``width`` pixels wide, as WebP. Returns its stored ref.

    Never wider than the source. Like optimise_image, it opens the source as a
    filesystem path (local backend).
    """
    with Image.open(source_ref) as img:
        img = _upright(
            img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        )
        if img.width > width:
            img = img.resize(
                (width, round(img.height * width / img.width)), Image.LANCZOS
            )
        out = io.BytesIO()
        img.save(out, "WEBP", quality=80, exif=b"")
    return storage.save(out.getvalue(), f"images/{variant}/{asset_id}.webp")


def extract_pdf_thumbnail(pdf_path: str, asset_id: str) -> str | None:
    """A picture of a PDF's first page, 400 pixels wide, as WebP. Returns its
    stored ref, or None if the page can't be drawn: the PDF is kept all the same.

    Drawn in a process of its own (pdf_first_page.py says why), which gets none
    of the service's settings.
    """
    try:
        done = subprocess.run(  # noqa: S603 - our own script, no shell
            [
                sys.executable,
                str(Path(__file__).with_name("pdf_first_page.py")),
                pdf_path,
            ],
            capture_output=True,
            timeout=PDF_SECONDS,
            check=True,
            env={"PATH": os.environ.get("PATH", "")},
        )
        return storage.save(done.stdout, f"pdfs/thumbnails/{asset_id}.webp")
    except subprocess.CalledProcessError as exc:
        # The last line of the traceback says what PDFium made of the file.
        reason = exc.stderr.decode(errors="replace").strip().rpartition("\n")[2]
        logger.warning(
            "pdf_thumbnail_failed", asset_id=asset_id, code=exc.returncode, error=reason
        )
    except Exception as exc:
        logger.warning("pdf_thumbnail_failed", asset_id=asset_id, error=str(exc))
    return None
