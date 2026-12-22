"""A saved page tree keeps only its three top-level keys; how it was saved
goes in the version, never in the tree."""

import pytest
from pydantic import ValidationError

from models.page_tree import PageTreeIn


def body(**extra) -> dict:
    return {"schema_version": "1.8", "canvas_max_width": "760px", "layout": [], **extra}


def test_unknown_top_level_keys_are_not_stored():
    tree = PageTreeIn.model_validate(
        body(
            __proto__={"polluted": True},
            published_version_id="0" * 24,
            title="<script>",
            theme={"x": 1},
        )
    )
    assert tree.tree_doc() == {
        "schema_version": "1.8",
        "canvas_max_width": "760px",
        "layout": [],
    }


def test_save_type_and_label_are_read_but_not_stored():
    tree = PageTreeIn.model_validate(body(_save_type="manual", _label="Draft 2"))
    assert (tree.save_type, tree.label) == ("manual", "Draft 2")
    assert set(tree.tree_doc()) == {"schema_version", "canvas_max_width", "layout"}


def test_save_type_defaults_to_autosave():
    tree = PageTreeIn.model_validate(body())
    assert (tree.save_type, tree.label) == ("autosave", None)


@pytest.mark.parametrize("save_type", ["published", "Manual", "", 1])
def test_other_save_types_are_refused(save_type):
    with pytest.raises(ValidationError):
        PageTreeIn.model_validate(body(_save_type=save_type))


def test_label_is_bounded():
    PageTreeIn.model_validate(body(_label="x" * 200))
    with pytest.raises(ValidationError):
        PageTreeIn.model_validate(body(_label="x" * 201))
