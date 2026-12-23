"""The sites a simulation block may frame (Security model SD-7).

An admin keeps the list; it is checked in the builder as the author types and
here on every save and restore. A site is a host name: an address matches when
its host is that name or ends with "." and that name, so "falstad.com" allows
"www.falstad.com" but not "evilfalstad.com" or "falstad.com.evil.example".

Until an admin first saves the list, DEFAULT_SITES applies, so simulations
keep saving after an upgrade.

The builder applies the same rule (``frontend/src/utils/simulation.ts``); keep
the two in step.
"""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Iterable
from typing import Any
from urllib.parse import urlsplit

from models.addresses import FRAME_PROPS
from techlearn_common.mongo import Database

COLLECTION = "simulation_sites"
DOC_ID = "allow_list"
MAX_SITES = 100

# The sites the builder names (Falstad, PhET, Wokwi) and other common free
# simulation sites for electronics, physics and maths.
DEFAULT_SITES: tuple[str, ...] = (
    "circuitverse.org",
    "falstad.com",
    "geogebra.org",
    "phet.colorado.edu",
    "tinkercad.com",
    "wokwi.com",
)

# Letters, digits and hyphens in each label, at least two labels, a top-level
# label that starts with a letter (so no IP addresses).
_HOST = re.compile(
    r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]",
    re.ASCII,
)


def normalise_site(value: str) -> str:
    """A site as stored: lower case, no trailing dot. Raises ValueError for
    anything but a plain host name (no scheme, path, port or IP address)."""
    if not isinstance(value, str):
        raise ValueError("Each site must be text")
    site = value.strip().lower().rstrip(".")
    if not _HOST.fullmatch(site):
        raise ValueError(
            f"{value[:80]!r} isn't a site name such as falstad.com (no https://, no path)"
        )
    try:
        ipaddress.ip_address(site)
    except ValueError:
        return site
    raise ValueError(f"{value[:80]!r} is an IP address; give the site's name")


def normalise_sites(values: list) -> list[str]:
    """The list as stored: each site normalised, duplicates removed, sorted."""
    if not isinstance(values, list):
        raise ValueError("sites must be a list")
    sites = sorted({normalise_site(v) for v in values})
    if len(sites) > MAX_SITES:
        raise ValueError(f"At most {MAX_SITES} sites")
    return sites


def address_host(address: str) -> str:
    """The host of an address, lower case and without a trailing dot; "" if it
    has none."""
    try:
        host = (urlsplit(address).hostname or "").rstrip(".")
        # Punycode, as the browser's URL gives it ("fälstad.com" -> "xn--...").
        host = (
            host.encode("idna").decode("ascii") if host and not host.isascii() else host
        )
    except ValueError, UnicodeError:
        return ""
    return host.lower()


def host_allowed(host: str, sites: Iterable[str]) -> bool:
    host = host.lower().rstrip(".")
    return bool(host) and any(host == s or host.endswith("." + s) for s in sites)


def tree_refusals(layout: list[Any], sites: Iterable[str]) -> list[str]:
    """One message per simulation address whose site isn't on the list,
    children included."""
    found: list[str] = []
    for block in layout or []:
        if not isinstance(block, dict):
            continue
        block_type = str(block.get("type", ""))
        props = block.get("props") or {}
        for name in FRAME_PROPS.get(block_type, ()):
            value = props.get(name)
            if isinstance(value, str) and value.strip():
                host = address_host(value.strip())
                if not host_allowed(host, sites):
                    found.append(
                        f"{block_type}.{name}: {host or value.strip()[:80]!r} isn't on the list of simulation sites"
                    )
        found.extend(tree_refusals(block.get("children") or [], sites))
    return found


async def load_sites(db: Database) -> tuple[list[str], bool]:
    """The list and whether it is still the default (no admin has saved one)."""
    doc = await db[COLLECTION].find_one({"_id": DOC_ID})
    if doc is None:
        return list(DEFAULT_SITES), True
    return list(doc.get("sites") or []), False


async def check_tree_sites(db: Database, layout: list[Any]) -> None:
    """Raise ValueError naming every simulation whose site isn't allowed."""
    if not _has_frames(layout):
        return
    sites, _ = await load_sites(db)
    refusals = tree_refusals(layout, sites)
    if refusals:
        raise ValueError(
            "; ".join(refusals[:5])
            + (f" (and {len(refusals) - 5} more)" if len(refusals) > 5 else "")
            + ". An admin can add a site under Settings, Simulation sites."
        )


def _has_frames(layout: list[Any]) -> bool:
    for block in layout or []:
        if isinstance(block, dict):
            if block.get("type") in FRAME_PROPS:
                return True
            if _has_frames(block.get("children") or []):
                return True
    return False
