"""A block's style keeps the builder's settings and nothing else, on save and on
restore; the names are the ones the frontend uses."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from models.block_style import STYLE_NAMES
from models.page_tree import PageTreeIn


def saved_style(style: object, nested: bool = False) -> object:
    def block(kind: str, **more: object) -> dict[str, object]:
        grid = {"x": 0, "y": 0, "w": 12, "h": 2}
        return {"id": kind, "type": kind, "grid": grid, "display_order": 0, **more}

    layout = [block("paragraph", style=style)]
    if nested:
        layout = [block("tabs", children=layout)]
    saved = PageTreeIn.model_validate({"layout": layout}).tree_doc()["layout"][0]
    return (saved["children"][0] if nested else saved)["style"]


@pytest.mark.parametrize("nested", [False, True])
def test_only_the_builders_settings_are_kept(nested: bool) -> None:
    own = {"padding": "1rem", "backgroundColor": "#eef", "width": None}
    more = {"position": "sticky", "zIndex": 5, "transform": "none", "--b-card": "red"}
    assert saved_style({**own, **more, "color": ["red"]}, nested) == own


def test_no_style_stays_no_style() -> None:
    assert saved_style(None) is None
    with pytest.raises(ValidationError):
        saved_style("padding: 1rem")


def test_the_frontend_has_the_same_names() -> None:
    for parent in Path(__file__).resolve().parents:
        contract = parent / "tests/contracts/block-style.json"
        if contract.is_file():
            assert set(json.loads(contract.read_text(encoding="utf-8"))) == STYLE_NAMES
            return
    pytest.skip("only the service is present")
