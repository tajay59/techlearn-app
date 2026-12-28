# pyright: strict
"""Where a file is used, read from what is stored: the pages of every kept
version, covers, series, the shop and the site's settings.

`asset_refs` can't answer this: the browser adds to it when a file is picked,
never takes anything away, and misses files set by their address (DATA-3). Until
`versions.asset_ids` exists (C-6) this looks for the file's ID in the stored
documents themselves. The ID is a UUID, so finding its text is proof enough,
whichever field it is in. It reads whole collections, so it is for a click on
Delete, not for a list.
"""

from collections.abc import AsyncIterable
from typing import cast

import bson
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument

from techlearn_common.mongo import Database, Document

_RAW = CodecOptions(document_class=RawBSONDocument)

# Collection, which documents count, and what a hit is called. A tutorial or a
# version is named by its tutorial instead.
_PLACES: list[tuple[str, Document, str | None]] = [
    ("tutorials", {}, None),
    ("versions", {}, None),
    ("series", {}, "a series"),
    ("series_versions", {}, "a series"),
    ("tracks", {}, "a track"),
    ("shop_products", {"is_active": True}, "a shop product"),
    ("platform_settings", {}, "the site's settings"),
]


async def find_uses(db: Database, asset_id: str) -> tuple[set[str], list[str]]:
    """The IDs of the tutorials that use a file, and the other places."""
    tutorials, places, _ = await find_uses_of_any(db, [asset_id])
    return tutorials, places


async def find_uses_of_any(
    db: Database, asset_ids: list[str]
) -> tuple[set[str], list[str], set[str]]:
    """The same for several files, in one pass: the tutorials, the other places,
    and which of the files they use."""
    needles = {asset_id: asset_id.encode() for asset_id in asset_ids if asset_id}
    tutorials: set[str] = set()
    places: list[str] = []
    used: set[str] = set()
    if not needles:
        return tutorials, places, used
    for collection, query, place in _PLACES:
        # The raw answers: nothing is decoded unless an ID is in it.
        batches = cast(
            "AsyncIterable[bytes]",
            db[collection].find_raw_batches(query, batch_size=50),
        )
        async for batch in batches:
            found = {i: n for i, n in needles.items() if n in batch}
            if not found:
                continue
            used |= found.keys()
            if place:
                if place not in places:
                    places.append(place)
                if len(used) == len(needles):
                    break
                continue
            for raw in bson.decode_all(batch, _RAW):  # pyright: ignore[reportUnknownMemberType]
                if any(n in raw.raw for n in found.values()):
                    tutorials.add(str(raw.get("tutorial_id") or raw["_id"]))
    return tutorials, places, used
