"""Block props that would put markup of the author's choosing in the page
(Security model TH-63, TH-64), and block IDs that would change an address
(TH-65).

TH-63, names.
A block's props are free-form JSON. The viewer gives a block component only
the props it declares (frontend/src/utils/blockProps.ts), but viewers before
that bound every prop with v-bind, and a prop the component didn't declare
fell through to its root element as an HTML attribute or DOM property: an
"onmouseover" string became an inline event handler, "innerHTML" replaced the
element's content with the author's HTML. Both run as script for every reader.
No block type uses these names, so they are refused on save too.

Only identifier-shaped names are accepted: Vue strips a leading "." (set as a
DOM property) or "^" (set as an attribute) from a bound key, so ".innerHTML"
and "^onmouseover" would get past a check on the names alone.

TH-64, element names. A heading's `level` and any `semanticTag` choose the
element with <component :is>, and Vue creates whatever it is given: a
heading saved with level "script" ran its text as script. They must name a
text element (frontend/src/utils/safeTag.ts applies the same list).

TH-65, IDs. The viewers put a block's ID in the address of the reader's
progress, so an ID with "../" in it sent that request, with the reader's or the
reviewing editor's token, to another API address.
(frontend/src/utils/blockId.ts applies the same pattern.)
"""

from __future__ import annotations

import re
from typing import Any

NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*", re.ASCII)

# DOM properties that parse what they are given as HTML, run it, or replace
# the element's content. Compared in lower case.
REFUSED_NAMES = frozenset(
    {
        "innerhtml",
        "outerhtml",
        "innertext",
        "outertext",
        "textcontent",
        "srcdoc",
        "formaction",
    }
)


def check_prop_names(props: dict[str, Any]) -> None:
    """Raise ValueError naming the first prop that could run as script."""
    for key in props or {}:
        if not NAME.fullmatch(str(key)):
            raise ValueError(
                f"Block property {key!r} isn't allowed: a property name has only "
                "letters, digits and underscores"
            )
        name = str(key).lower()
        # Event handlers: onclick, onmouseover, ONFOCUS…
        if name.startswith("on") or name in REFUSED_NAMES:
            raise ValueError(
                f"Block property {key!r} isn't allowed: no block uses it, and it "
                "could run as script on the page"
            )


# The elements a heading's level or a semanticTag may name (SemanticTag in
# frontend/src/types/blocks/textConfig.ts).
TEXT_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6", "p", "span"})
# Block types whose `level` names their element.
LEVEL_BLOCKS = frozenset({"heading", "section_heading"})


def _check_tag(key: str, value: Any) -> None:
    if value in (None, ""):
        return
    if not isinstance(value, str) or value not in TEXT_TAGS:
        raise ValueError(
            f"Block property {key!r} isn't allowed to be {value!r}: it must be "
            "h1 to h6, p or span"
        )


def _check_semantic_tags(value: Any) -> None:
    """Every `semanticTag`, however deep in the props (text configs nest)."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "semanticTag":
                _check_tag(key, item)
            else:
                _check_semantic_tags(item)
    elif isinstance(value, list):
        for item in value:
            _check_semantic_tags(item)


def check_tag_names(block_type: str, props: dict[str, Any]) -> None:
    """Raise ValueError if a prop names an element other than a text element."""
    if block_type in LEVEL_BLOCKS:
        _check_tag("level", (props or {}).get("level"))
    _check_semantic_tags(props or {})


# The builder makes UUIDs and the seed script ObjectIds.
BLOCK_ID = re.compile(r"[A-Za-z0-9_-]{1,64}", re.ASCII)


def check_block_id(block_id: Any) -> None:
    """Raise ValueError if the ID could change an address it is put in."""
    if not isinstance(block_id, str) or not BLOCK_ID.fullmatch(block_id):
        raise ValueError(
            f"Block id {str(block_id)[:80]!r} isn't allowed: an id has 1 to 64 "
            "letters, digits, hyphens and underscores"
        )


def check_block_props(block_type: str, props: dict[str, Any]) -> None:
    check_prop_names(props)
    check_tag_names(block_type, props)


def check_tree_block_props(layout: list[Any]) -> None:
    """check_block_id and check_block_props for every block of a stored page tree,
    children included: for trees that don't pass through PageTreeIn, such as a version
    being restored."""
    for block in layout or []:
        if isinstance(block, dict):
            if "id" in block:
                check_block_id(block["id"])
            props = block.get("props")
            check_block_props(
                str(block.get("type", "")), props if isinstance(props, dict) else {}
            )
            check_tree_block_props(block.get("children") or [])
