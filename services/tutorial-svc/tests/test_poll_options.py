"""Which options a stored poll has, and who sees its results: the same as in
the page (frontend/src/utils/poll.spec.ts), by the contract both follow."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from models.page_tree import PageTreeIn
from utils.polls import MAX_OPTIONS, option_ids, visibility

CONTRACT = Path(__file__).resolve().parents[3] / "tests/contracts/poll-options.json"
_contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
CASES = _contract["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_a_stored_poll_means_the_same_as_in_the_page(case):
    assert option_ids(case["props"]) == case["ids"]
    assert visibility(case["props"]) == case["visibility"]


def test_a_poll_stored_with_too_many_options_has_its_first_ones():
    """And quickly: anyone may read a poll. The IDs here collide, which made each
    option search past all the others."""
    assert _contract["max_options"] == MAX_OPTIONS
    many = 20_000
    props = {
        "options": [f"Option {i}" for i in range(many)],
        "choices": [{"id": f"o{i}", "text": "gone"} for i in range(1, many)],
    }
    ids = option_ids(props)
    assert len(ids) == len(set(ids)) == MAX_OPTIONS


def _page(props: dict) -> dict:
    poll = {
        "id": "p1",
        "type": "poll",
        "grid": {"x": 0, "y": 0, "w": 12, "h": 4},
        "display_order": 0,
        "props": props,
    }
    tabs = {**poll, "id": "t1", "type": "tabs", "props": {}, "children": [poll]}
    return {"layout": [tabs]}


@pytest.mark.parametrize("name", ["options", "choices"])
def test_a_page_with_a_poll_of_too_many_options_is_refused(name):
    PageTreeIn.model_validate(_page({name: ["x"] * MAX_OPTIONS}))
    with pytest.raises(ValidationError, match=f"at most {MAX_OPTIONS} options"):
        PageTreeIn.model_validate(_page({name: ["x"] * (MAX_OPTIONS + 1)}))
