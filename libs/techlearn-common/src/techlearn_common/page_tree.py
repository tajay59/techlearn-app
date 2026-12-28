# pyright: strict
"""The part of a stored page tree that a reader sees."""

from typing import Any

from techlearn_common.narrow import is_dict, is_list

# The setting that lists a container's slots; each slot names its blocks.
_SLOTS = {"tabs": "tabs", "accordion": "items"}


def _named(block: dict[Any, Any]) -> set[str] | None:
    """The blocks that a container's slots name, or None if every block in it
    is shown: other containers, and pages from before slots named blocks."""
    key = _SLOTS.get(str(block.get("type")))
    props = block.get("props")
    slots = props.get(key) if key and is_dict(props) else None
    if not is_list(slots):
        return None
    names = [s["blockIds"] for s in slots if is_dict(s) and is_list(s.get("blockIds"))]
    if slots and not names:
        return None
    return {i for ids in names for i in ids if isinstance(i, str)}


def shown_blocks(blocks: Any) -> list[Any]:
    """These blocks without those the author has hidden, and without what a
    removed tab or accordion item left behind. The stored tree isn't changed."""
    shown: list[Any] = []
    for block in blocks if is_list(blocks) else []:
        if is_dict(block):
            if block.get("visible") is False:
                continue
            children = block.get("children")
            if children and is_list(children):
                named = _named(block)
                kept = [
                    c
                    for c in children
                    if named is None or (is_dict(c) and c.get("id") in named)
                ]
                block = {**block, "children": shown_blocks(kept)}
        shown.append(block)
    return shown
