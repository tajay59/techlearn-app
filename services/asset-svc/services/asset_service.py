import io
from pathlib import Path
from typing import BinaryIO

import structlog
from PIL import Image

from storage import storage

logger = structlog.get_logger()


class UnreadablePicture(Exception):
    """The upload is no picture Pillow can read: damaged, or too many pixels."""


async def save_file(
    stream: BinaryIO, asset_id: str, original_name: str, subdir: str
) -> str:
    # Cut short: with the ID in front, a file name can't pass 255 bytes.
    ext = Path(original_name).suffix.lower()[:16]
    key = f"{subdir}/{asset_id}{ext}"
    return storage.save_stream(stream, key)


def _read_picture(stored_ref: str) -> Image.Image:
    """The whole picture, decoded, without its EXIF data and colour profile."""
    try:
        with Image.open(stored_ref) as img:
            # Strip EXIF/metadata to avoid leaking location or device info.
            img.info.pop("exif", None)
            img.info.pop("icc_profile", None)

            # Preserve transparency: P+transparency, RGBA, LA all map to RGBA.
            has_alpha = img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            )
            return img.convert("RGBA" if has_alpha else "RGB")
    except Exception as exc:
        # An error of the disk has a number, one of Pillow's about the content
        # hasn't, although some of them are OSErrors as well.
        if isinstance(exc, MemoryError) or getattr(exc, "errno", None) is not None:
            raise
        raise UnreadablePicture(str(exc)) from exc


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
        img = _read_picture(original_stored_ref)

        opt = img.copy()
        opt.thumbnail((1920, 1920), Image.LANCZOS)
        width, height = opt.size
        opt_io = io.BytesIO()
        opt.save(opt_io, "WEBP", quality=85, exif=b"")
        opt_data = opt_io.getvalue()

        thumb = img.copy()
        thumb.thumbnail((200, 200), Image.LANCZOS)
        thumb_io = io.BytesIO()
        thumb.save(thumb_io, "WEBP", quality=75, exif=b"")
        thumb_data = thumb_io.getvalue()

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
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        if img.width > width:
            img = img.resize(
                (width, round(img.height * width / img.width)), Image.LANCZOS
            )
        out = io.BytesIO()
        img.save(out, "WEBP", quality=80, exif=b"")
    return storage.save(out.getvalue(), f"images/{variant}/{asset_id}.webp")


def extract_pdf_thumbnail(pdf_path: str, asset_id: str) -> str | None:
    """Render page 0 of a PDF to a 400px-wide WebP thumbnail.
    Returns the stored_ref string, or None on failure.
    Requires pymupdf (import fitz).
    """
    try:
        import fitz  # pymupdf

        doc = fitz.open(pdf_path)
        page = doc[0]
        # Scale to ~400px wide at 72 dpi → matrix scales proportionally
        zoom = 400 / page.rect.width
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        buf = io.BytesIO()
        img.save(buf, "WEBP", quality=75)
        thumb_ref = storage.save(buf.getvalue(), f"pdfs/thumbnails/{asset_id}.webp")
        doc.close()
        return thumb_ref
    except Exception as exc:
        logger.warning("PDF thumbnail extraction failed for %s: %s", asset_id, exc)
        return None
