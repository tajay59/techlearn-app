"""Draws the first page of a PDF as a small WebP picture, on standard output.

A program of its own, started by extract_pdf_thumbnail (asset_service.py) for
one file: PDFium is native code that reads whatever was uploaded, and it isn't
safe to use from two threads. If a file crashes it, only this process ends.

    python pdf_first_page.py <the PDF>
"""

import io
import resource
import sys

import pypdfium2 as pdfium

WIDTH, MAX_HEIGHT = 400, 800  # pixels; the second is for very long pages
MAX_MEMORY = 256 * 1024**2  # bytes; the container has 320 MB, one page takes 60


def first_page(path: str) -> bytes:
    with pdfium.PdfDocument(path) as pdf:
        page = pdf[0]
        width, height = page.get_size()
        scale = min(WIDTH / width, MAX_HEIGHT / height)
        picture = page.render(scale=scale).to_pil().convert("RGB")
    out = io.BytesIO()
    picture.save(out, "WEBP", quality=75)
    return out.getvalue()


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (MAX_MEMORY, MAX_MEMORY))
    sys.stdout.buffer.write(first_page(sys.argv[1]))
