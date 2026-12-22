"""Regression tests for Security model TH-65: a block ID that could change the
address it is put in is refused on save and on restore."""

import re
import uuid
from pathlib import Path

import pytest
from bson import ObjectId
from pydantic import ValidationError

from models.block_props import BLOCK_ID, check_tree_block_props
from models.page_tree import PageTreeIn

# From the security review of PR #60 (2026-12-18).
ATTACK = "../../../tutorials/64b000000000000000000001/approve?x="

REFUSED = [
    ATTACK,
    "..",
    ".",
    "",
    " ",
    "a/b",
    "a\\b",
    "a?b",
    "a#b",
    "a%2Fb",
    "%2e%2e",
    "a b",
    "b1\n",
    "é",
    "٣",
    "a" * 65,
]
ACCEPTED = [str(uuid.uuid4()), str(ObjectId()), "b1", "acc_x7Yz", "a" * 64]


def tree(block_id, nested: bool = False) -> dict:
    grid = {"x": 0, "y": 0, "w": 12, "h": 2}
    block = {
        "id": block_id,
        "type": "procedure",
        "grid": grid,
        "display_order": 0,
        "props": {},
    }
    if nested:
        block = {
            "id": "tabs",
            "type": "tabs",
            "grid": grid,
            "display_order": 0,
            "props": {},
            "children": [block],
        }
    return {"schema_version": "1.0", "layout": [block]}


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize("block_id", REFUSED)
def test_refused_on_save_and_restore(block_id, nested):
    with pytest.raises(ValidationError, match="Block id"):
        PageTreeIn.model_validate(tree(block_id, nested))
    with pytest.raises(ValueError, match="Block id"):
        check_tree_block_props(tree(block_id, nested)["layout"])


@pytest.mark.parametrize("block_id", ACCEPTED)
def test_ids_in_use_are_accepted(block_id):
    PageTreeIn.model_validate(tree(block_id, nested=True))
    check_tree_block_props(tree(block_id, nested=True)["layout"])


def test_viewer_uses_the_same_pattern():
    source = Path(__file__).parents[3] / "frontend/src/utils/blockId.ts"
    if not source.exists():
        pytest.skip("frontend source isn't here")
    assert (
        re.search(r"BLOCK_ID = /\^(.+)\$/", source.read_text(encoding="utf-8")).group(1)
        == BLOCK_ID.pattern
    )
