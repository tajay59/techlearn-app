"""Addresses that authors type into blocks (Security model TH-61).

A link may only be ``https:`` or on this site (``/path``, ``#anchor``): a
``javascript:``, ``data:`` or ``vbscript:`` address would run in the session of
whoever opens or clicks it, including the editor reviewing the tutorial. A video
is framed only from YouTube's no-cookie player or Vimeo's player, and a
simulation only from an ``https:`` address (ADR-0010).

The viewer applies the same rules to what is already stored
(``frontend/src/utils/safeUrl.ts``); keep the two in step.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qs, urlsplit

# Block type -> props holding a link that readers can click.
LINK_PROPS: dict[str, tuple[str, ...]] = {
    "button": ("url",),
    "hero": ("cta_url", "cta2_url"),
    "image": ("href",),
}

# Block type -> props holding a file to fetch or download: like a link, but
# an #anchor can't be a file.
FILE_PROPS: dict[str, tuple[str, ...]] = {
    "download": ("src",),
    "pdf_viewer": ("src",),
}

# Block type -> prop holding a video address to frame.
VIDEO_PROPS: dict[str, str] = {"video": "embed_url"}

# Block type -> props holding a page to frame, sandboxed, from another origin.
# The builder's panel writes `src`, which the viewer frames. It falls back to
# `embed_src`, an older name a stored block may have, so both are checked.
FRAME_PROPS: dict[str, tuple[str, ...]] = {
    t: ("src", "embed_src")
    for t in (
        "sim_electronics",
        "sim_physics",
        "sim_embedded",
        "sim_signal",
        "sim_weather",
        "sim_control",
    )
}

# Characters browsers strip or skip inside an address (control characters,
# spaces, DEL), so "java\tscript:" still runs; and backslashes, which
# browsers read as slashes ("/\evil.example" is another site).
_UNSAFE_CHARS = re.compile(r"[\x00-\x20\x7f\\]")

_YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}
_VIMEO_HOSTS = {"vimeo.com", "www.vimeo.com", "player.vimeo.com"}
# ASCII only, as in JavaScript: Python's \d would also match other digits.
_YOUTUBE_ID = re.compile(r"[A-Za-z0-9_-]{11}", re.ASCII)
_YOUTUBE_PATH = re.compile(r"/(?:embed|shorts|live|v)/([^/?#]+)", re.ASCII)
_VIMEO_PATH = re.compile(r"/(?:video/)?(\d+)(?:/([0-9a-f]+))?/?", re.ASCII)
_HEX = re.compile(r"[0-9a-f]+", re.ASCII)
_SECONDS = re.compile(r"(\d+)s?", re.ASCII)


def is_https(value: str) -> bool:
    """An absolute ``https:`` address with a host."""
    if _UNSAFE_CHARS.search(value):
        return False
    try:
        parts = urlsplit(value)
        # An out-of-range or non-numeric port raises, as the browser refuses it.
        _ = parts.port
    except ValueError:
        return False
    return (
        value[:8].lower() == "https://"
        and parts.scheme == "https"
        and bool(parts.hostname)
    )


def is_safe_link(value: str) -> bool:
    """``https:``, or this site's own ``/path`` or ``#anchor``."""
    if _UNSAFE_CHARS.search(value):
        return False
    if value.startswith("#"):
        return True
    if value.startswith("/"):
        return not value.startswith("//")
    return is_https(value)


def is_safe_file(value: str) -> bool:
    """``https:``, or this site's own ``/path``."""
    return not value.startswith("#") and is_safe_link(value)


def video_embed(value: str) -> str | None:
    """The player address to frame for a YouTube or Vimeo link, else None."""
    if _UNSAFE_CHARS.search(value):
        return None
    try:
        parts = urlsplit(value)
        _ = parts.port  # raises for a port the browser would refuse, as in is_https
    except ValueError:
        return None
    if parts.scheme not in ("https", "http"):
        return None
    host = (parts.hostname or "").lower()
    query = parse_qs(parts.query)

    if host == "youtu.be" or host in _YOUTUBE_HOSTS:
        if host == "youtu.be":
            video_id = parts.path.strip("/").split("/")[0]
        elif parts.path == "/watch":
            video_id = (query.get("v") or [""])[0]
        else:
            m = _YOUTUBE_PATH.match(parts.path)
            video_id = m.group(1) if m else ""
        if not _YOUTUBE_ID.fullmatch(video_id):
            return None
        start = (query.get("start") or query.get("t") or [""])[0]
        m = _SECONDS.fullmatch(start)
        return f"https://www.youtube-nocookie.com/embed/{video_id}" + (
            f"?start={m.group(1)}" if m else ""
        )

    if host in _VIMEO_HOSTS:
        m = _VIMEO_PATH.fullmatch(parts.path)
        if not m:
            return None
        private_hash = m.group(2) or (query.get("h") or [""])[0]
        suffix = (
            f"?h={private_hash}"
            if private_hash and _HEX.fullmatch(private_hash)
            else ""
        )
        return f"https://player.vimeo.com/video/{m.group(1)}{suffix}"

    return None


def check_block_addresses(block_type: str, props: dict[str, Any]) -> None:
    """Raise ValueError for an unsafe address in a block's props. Surrounding
    spaces are removed in place (an address pasted with a trailing space)."""

    def text(name: str) -> str:
        value = props.get(name)
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ValueError(f"{block_type}.{name} must be text")
        value = value.strip()
        props[name] = value
        return value

    for name in LINK_PROPS.get(block_type, ()):
        if block_type == "button" and props.get("action_type") == "scroll":
            continue  # `url` holds the id of the block to scroll to, not an address
        value = text(name)
        if value and not is_safe_link(value):
            raise ValueError(
                f"{block_type}.{name}: links must start with https:// or / (this site); got {value[:80]!r}"
            )
    for name in FILE_PROPS.get(block_type, ()):
        value = text(name)
        if value and not is_safe_file(value):
            raise ValueError(
                f"{block_type}.{name}: files must come from an https:// address or this site (/…); got {value[:80]!r}"
            )
    # An uploaded video ignores embed_url, which the panel then hides.
    if block_type in VIDEO_PROPS and props.get("source_type") not in ("asset", "local"):
        value = text(VIDEO_PROPS[block_type])
        if value and video_embed(value) is None:
            raise ValueError(
                f"video.embed_url: only YouTube and Vimeo videos can be embedded; got {value[:80]!r}"
            )
    for name in FRAME_PROPS.get(block_type, ()):
        value = text(name)
        if value and not is_https(value):
            raise ValueError(
                f"{block_type}.{name}: simulations must use an https:// address; got {value[:80]!r}"
            )


def check_tree_addresses(layout: list[Any]) -> None:
    """check_block_addresses for every block of a stored page tree, children
    included: for trees that don't pass through PageTreeIn, such as a version
    being restored."""
    for block in layout or []:
        if isinstance(block, dict):
            check_block_addresses(str(block.get("type", "")), block.get("props") or {})
            check_tree_addresses(block.get("children") or [])
