"""Annotated-code annotations are bounded on save (models/page_tree.py): the
viewer writes one CSS rule per annotated line, with the annotation's colour,
into a <style> element."""

import pytest
from pydantic import ValidationError

from models.page_tree import (
    MAX_ANNOTATED_LINE,
    MAX_ANNOTATED_SPAN,
    MAX_ANNOTATIONS,
    PageTreeIn,
)


def tree(annotations, nested=False):
    block = {
        "id": "c1",
        "type": "annotated_code",
        "grid": {"x": 0, "y": 0, "w": 12, "h": 6},
        "display_order": 0,
        "props": {"code": "print(1)\nprint(2)", "annotations": annotations},
    }
    if nested:
        block = {
            "id": "s1",
            "type": "accordion",
            "grid": {"x": 0, "y": 0, "w": 12, "h": 8},
            "display_order": 0,
            "props": {},
            "children": [block],
        }
    return {"schema_version": "1.0", "layout": [block]}


def ann(**fields):
    return {"id": "a1", "label": "Loop", "color": "#3b82f6", "line_start": 1, **fields}


@pytest.mark.parametrize(
    "annotations",
    [
        [],
        [ann()],
        [ann(line_end=2)],
        [ann(line_end=None)],
        [
            ann(
                color="#ABCDEF",
                line_start=MAX_ANNOTATED_LINE - MAX_ANNOTATED_SPAN + 1,
                line_end=MAX_ANNOTATED_LINE,
            )
        ],
        [{k: v for k, v in ann().items() if k != "color"}],
        [ann(id=f"a{i}") for i in range(MAX_ANNOTATIONS)],
    ],
)
def test_what_the_builder_makes_saves(annotations):
    PageTreeIn.model_validate(tree(annotations))


@pytest.mark.parametrize(
    "annotations",
    [
        [ann(line_start=1, line_end=1_000_000_000)],
        [ann(line_start=0)],
        [ann(line_start=-5)],
        [ann(line_start=2.5)],
        [ann(line_start="3")],
        [ann(line_start=True)],
        [ann(line_start=5, line_end=4)],
        [ann(line_start=1, line_end=MAX_ANNOTATED_SPAN + 1)],
        [ann(line_start=MAX_ANNOTATED_LINE + 1)],
        [ann(color="red;} body{display:none")],
        [ann(color="#3b82f6aa")],
        [ann(color="rgb(0,0,0)")],
        [ann(color=None, line_start=None)],
        ["not an annotation"],
        [ann(id=f"a{i}") for i in range(MAX_ANNOTATIONS + 1)],
    ],
)
def test_unbounded_or_unsafe_annotations_are_refused(annotations):
    with pytest.raises(ValidationError, match="Annotated code"):
        PageTreeIn.model_validate(tree(annotations))


def test_nested_blocks_are_checked():
    with pytest.raises(ValidationError, match="Annotated code"):
        PageTreeIn.model_validate(tree([ann(line_end=1_000_000)], nested=True))


def test_annotations_must_be_a_list():
    with pytest.raises(ValidationError, match="Annotated code"):
        PageTreeIn.model_validate(tree({"a1": ann()}))
