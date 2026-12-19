import re
from pathlib import Path


def sanitise_filename(raw: str | None, max_len: int = 255) -> str:
    """Return a safe filename from an arbitrary client-supplied string.

    Strips directory components (path traversal), control characters,
    and null bytes. Caps length. Falls back to 'upload' if nothing remains.
    """
    if not raw:
        return "upload"
    # Take only the final path component — drops any ../../ prefix
    name = Path(raw).name
    # Strip ASCII control characters (0x00–0x1f) and null bytes
    name = re.sub(r"[\x00-\x1f]", "", name)
    # Strip leading dots/spaces that could hide files on some filesystems
    name = name.lstrip(". ")
    return name[:max_len] or "upload"
