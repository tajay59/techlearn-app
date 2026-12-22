"""Regression tests for Security model TH-63: block prop names that would run
as script if they reached the page are refused on save and on restore."""

import pytest
from pydantic import ValidationError

from models.block_props import (
    check_block_props,
    check_prop_names,
    check_tree_block_props,
)
from models.page_tree import PageTreeIn


def tree(block_type: str, props: dict, nested: bool = False) -> dict:
    block = {
        "id": "b1",
        "type": block_type,
        "grid": {"x": 0, "y": 0, "w": 12, "h": 2},
        "display_order": 0,
        "props": props,
    }
    if nested:
        block = {
            "id": "tabs",
            "type": "tabs",
            "grid": {"x": 0, "y": 0, "w": 12, "h": 4},
            "display_order": 0,
            "props": {},
            "children": [block],
        }
    return {"schema_version": "1.0", "layout": [block]}


# The confirmed attack (2026-12-17): these ran as script in headless Chrome.
CONFIRMED = [
    ("image", "innerHTML", '<img src=x onerror="alert(1)">'),
    ("download", "onmouseover", "alert(1)"),
    ("download", "onfocus", "alert(1)"),
]

# Vue strips a leading "." or "^" from a bound key, and "xlink:href" binds an SVG
# link, so names that aren't identifiers are refused as well.
REFUSED = [
    "onclick",
    "ONERROR",
    "onAnimationStart",
    " onload",
    "on-click",
    ".innerHTML",
    "^onmouseover",
    "^href",
    ".srcdoc",
    "xlink:href",
    "inner HTML",
    "",
    "innerhtml",
    "outerHTML",
    "innerText",
    "outerText",
    "textContent",
    "srcdoc",
    "formAction",
]


@pytest.mark.parametrize("block_type,key,value", CONFIRMED)
def test_confirmed_attack_is_refused(block_type, key, value):
    with pytest.raises(ValidationError, match="isn't allowed"):
        PageTreeIn.model_validate(tree(block_type, {"title": "x", key: value}))


@pytest.mark.parametrize("key", REFUSED)
def test_script_prop_names_are_refused(key):
    with pytest.raises(ValidationError, match="isn't allowed"):
        PageTreeIn.model_validate(tree("paragraph", {"text": "hi", key: "alert(1)"}))


@pytest.mark.parametrize("key", REFUSED)
def test_refused_inside_a_container_too(key):
    with pytest.raises(ValidationError, match="isn't allowed"):
        PageTreeIn.model_validate(tree("paragraph", {key: "alert(1)"}, nested=True))


def test_ordinary_props_are_kept():
    props = {
        "text": "hi",
        "font_size": 16,
        "textConfig": {"content": {"text": "hi"}},
        "content": "x",
        "src": "/media/a.pdf",
        "button_text": "Go",
        "alt": "A photo",
    }
    page = PageTreeIn.model_validate(tree("paragraph", props))
    assert page.layout[0].props == props


@pytest.mark.parametrize("key", ["one_shot", "only"])
def test_names_merely_starting_with_on_are_refused_too(key):
    # Documented limit: no block prop may start with "on" (CLAUDE.md, the rule that
    # block components get only the props they declare).
    with pytest.raises(ValueError):
        check_prop_names({key: True})


def test_restore_check_walks_children():
    layout = tree("download", {"onmouseover": "alert(1)"}, nested=True)["layout"]
    with pytest.raises(ValueError, match="onmouseover"):
        check_tree_block_props(layout)


def test_restore_check_ignores_malformed_blocks():
    check_tree_block_props(
        [None, "x", {"props": None}, {"props": ["onclick"]}, {"children": None}]
    )


# --- TH-64: element names -------------------------------------------------------
# The confirmed attack (2026-12-17): both ran their text as script in Chrome.


def heading(props, block_type="heading"):
    return tree(block_type, props)


@pytest.mark.parametrize(
    "props",
    [
        {"level": "script", "text": "alert(1)"},
        {
            "text": "x",
            "textConfig": {"content": {"text": "alert(1)", "semanticTag": "script"}},
        },
    ],
)
def test_confirmed_tag_attack_is_refused(props):
    with pytest.raises(ValidationError, match="h1 to h6, p or span"):
        PageTreeIn.model_validate(heading(props))


@pytest.mark.parametrize(
    "bad",
    [
        "script",
        "SCRIPT",
        "iframe",
        "img",
        "style",
        "svg",
        "a",
        "h7",
        " h1",
        1,
        ["h1"],
        {"x": 1},
    ],
)
@pytest.mark.parametrize(
    "where",
    [
        ("heading", lambda v: {"level": v}),
        ("section_heading", lambda v: {"level": v}),
        (
            "section_heading",
            lambda v: {"numberConfig": {"content": {"semanticTag": v}}},
        ),
        ("hero", lambda v: {"titleConfig": {"content": {"semanticTag": v}}}),
        ("hero", lambda v: {"subtitleConfig": {"content": {"semanticTag": v}}}),
        ("paragraph", lambda v: {"semanticTag": v}),
        ("tabs", lambda v: {"items": [{"label": "a", "config": {"semanticTag": v}}]}),
    ],
)
def test_element_names_other_than_text_are_refused(bad, where):
    block_type, make = where
    with pytest.raises(ValueError):
        check_block_props(block_type, make(bad))


@pytest.mark.parametrize(
    "tag", ["h1", "h2", "h3", "h4", "h5", "h6", "p", "span", None, ""]
)
def test_text_elements_are_kept(tag):
    props = {
        "level": tag,
        "text": "x",
        "textConfig": {"content": {"text": "x", "semanticTag": tag}},
    }
    page = PageTreeIn.model_validate(heading(props))
    assert page.layout[0].props == props


def test_other_blocks_may_use_level_for_something_else():
    # Only headings and section headings name their element with `level`.
    check_block_props("callout", {"level": "warning"})


def test_restore_check_covers_element_names():
    layout = tree("heading", {"level": "script"}, nested=True)["layout"]
    with pytest.raises(ValueError, match="h1 to h6"):
        check_tree_block_props(layout)
