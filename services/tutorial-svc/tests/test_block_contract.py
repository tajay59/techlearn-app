"""The block contract (Test Strategy section 4.3, roadmap P1-1): every block
type the builder's palette can create is accepted on save. Five weren't, so
authors who used them lost their work to a 422.

Two checks. The frontend's test (BuilderPalette.spec.ts) adds one block of every
palette type with its default props and commits the page tree as
tests/contracts/palette-page-tree.json; this validates that file as a save does.
The blocks an accordion or tabs block can hold are read from the builder's Vue
files directly."""

import json
import re
from pathlib import Path

import pytest

from models.page_tree import KNOWN_BLOCK_TYPES, PageTreeIn

BUILDER = Path("frontend/src/components/builder")
# Every list the builder adds blocks from: the palette, and the block types an
# accordion or tabs block can hold.
SOURCES = [
    BUILDER / "BuilderPalette.vue",
    BUILDER / "blocks/BuilderAccordion.vue",
    BUILDER / "blocks/BuilderTabs.vue",
]
TYPE_ENTRY = re.compile(r"""\btype:\s*['"]([^'"]+)['"]""")


def frontend_root() -> Path | None:
    """The checkout's root, or None when only the service is present (as in
    its dev container, where the source is mounted at /app)."""
    for parent in Path(__file__).resolve().parents:
        if (parent / SOURCES[0]).is_file():
            return parent
    return None


def builder_types() -> list[str]:
    root = frontend_root()
    if root is None:
        return []
    found = []
    for source in SOURCES:
        assert (root / source).is_file(), f"{source} not found: update SOURCES"
        types = TYPE_ENTRY.findall((root / source).read_text(encoding="utf-8"))
        assert types, f"no block types found in {source}: update TYPE_ENTRY"
        found += types
    return sorted(set(found))


def palette_page_tree() -> Path | None:
    """The committed page tree, or None when only the service is present."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "tests/contracts/palette-page-tree.json").is_file():
            return parent / "tests/contracts/palette-page-tree.json"
    return None


TYPES = builder_types()
needs_frontend = pytest.mark.skipif(
    not TYPES, reason="the frontend isn't in this checkout"
)


@needs_frontend
def test_every_builder_type_is_known():
    assert len(TYPES) >= 30, (
        "fewer block types than expected: check TYPE_ENTRY against the palette"
    )
    missing = sorted(set(TYPES) - KNOWN_BLOCK_TYPES)
    assert not missing, (
        f"The builder offers {missing} but tutorial-svc rejects them on save: add them to "
        "KNOWN_BLOCK_TYPES in models/page_tree.py (CLAUDE.md, 'Adding a block type')"
    )


@needs_frontend
@pytest.mark.parametrize("block_type", TYPES or ["(none)"])
def test_a_page_with_each_builder_type_saves(block_type):
    block = {
        "id": "b1",
        "type": block_type,
        "grid": {"x": 0, "y": 0, "w": 6, "h": 2},
        "display_order": 0,
        "props": {},
    }
    PageTreeIn.model_validate({"schema_version": "1.0", "layout": [block]})


@needs_frontend
def test_the_palettes_page_tree_saves():
    """Every palette type with its real default props (Test Strategy 4.3)."""
    path = palette_page_tree()
    assert path, (
        "tests/contracts/palette-page-tree.json is missing: run `npm run test -- -u` in frontend/"
    )
    tree = json.loads(path.read_text(encoding="utf-8"))
    saved = PageTreeIn.model_validate(tree)
    in_palette = TYPE_ENTRY.findall(
        (frontend_root() / SOURCES[0]).read_text(encoding="utf-8")
    )
    assert sorted(b.type for b in saved.layout) == sorted(in_palette)


@pytest.mark.parametrize(
    "block_type",
    [
        "carousel",
        "flashcard_deck",
        "image_hotspot",
        "comparison_table",
        "annotated_code",
    ],
)
def test_the_five_that_were_refused_save_now(block_type):
    assert block_type in KNOWN_BLOCK_TYPES
