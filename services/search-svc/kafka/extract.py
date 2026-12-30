# pyright: strict
from typing import Any

from techlearn_common.narrow import is_dict, is_list
from techlearn_common.page_tree import shown_blocks

TEXT_BEARING_PROPS = {
    "hero": ["title", "subtitle"],
    "heading": ["text"],
    "paragraph": ["text"],
    "code_block": ["code"],
    "quiz": ["questions"],
    "timeline": ["events"],
    # Accepted on save since roadmap P1-1.
    "carousel": ["slides"],
    "flashcard_deck": ["title", "cards"],
    "image_hotspot": ["alt", "pins"],
    "comparison_table": ["title", "columns", "rows"],
    "annotated_code": ["filename", "code", "annotations"],
}


def extract_text(page_tree: dict[str, Any]) -> str:
    """The words a reader can find on the page."""
    parts: list[str] = []
    for block in shown_blocks(page_tree.get("layout")):
        _extract_block(block, parts)
    return " ".join(parts)


def _extract_block(block: dict[str, Any], parts: list[str]) -> None:
    btype = block.get("type", "")
    props = block.get("props", {})
    fields = TEXT_BEARING_PROPS.get(btype, [])

    for field in fields:
        val = props.get(field)
        if isinstance(val, str):
            parts.append(val)
        elif is_list(val):
            _extract_list(val, parts, depth=0)

    for child in block.get("children", []):
        _extract_block(child, parts)


# Keys in list items that hold identifiers, addresses, kinds or styling, never
# words a reader would search for: "id", "image_asset_id", "assetId",
# "blockIds", "embed_url", "callout_type", "badge_color", "dot_size", ...
_NON_TEXT_KEYS = {"icon", "highlight"}
_NON_TEXT_ENDINGS = (
    "id",
    "ids",
    "src",
    "href",
    "url",
    "urls",
    "type",
    "color",
    "colour",
    "size",
)


def _is_text_key(key: str) -> bool:
    k = key.lower()
    return k not in _NON_TEXT_KEYS and not k.endswith(_NON_TEXT_ENDINGS)


def _extract_list(items: list[Any], parts: list[str], depth: int) -> None:
    """Strings in a list, and the text values of its items. Goes one level
    further, for lists inside items such as a quiz question's options or a
    comparison row's cells."""
    for item in items:
        if isinstance(item, str):
            parts.append(item)
        elif is_dict(item):
            for key, v in item.items():
                if not _is_text_key(key):
                    continue
                if isinstance(v, str):
                    parts.append(v)
                elif is_list(v) and depth == 0:
                    _extract_list(v, parts, depth=1)
