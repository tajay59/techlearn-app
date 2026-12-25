"""Which options a stored poll has, and who sees its results: the same as in
the page (frontend/src/utils/poll.spec.ts), by the contract both follow."""

import json
from pathlib import Path

import pytest

from utils.polls import option_ids, visibility

CONTRACT = Path(__file__).resolve().parents[3] / "tests/contracts/poll-options.json"
CASES = json.loads(CONTRACT.read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_a_stored_poll_means_the_same_as_in_the_page(case):
    assert option_ids(case["props"]) == case["ids"]
    assert visibility(case["props"]) == case["visibility"]
