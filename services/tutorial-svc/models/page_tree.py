# pyright: strict
from __future__ import annotations

from typing import Any, Literal, TypeGuard

from pydantic import BaseModel, Field, field_validator, model_validator

from models.addresses import check_block_addresses
from models.block_props import check_block_id, check_block_props
from models.block_style import own_style
from techlearn_common.narrow import is_dict, is_list
from utils.polls import MAX_OPTIONS

KNOWN_BLOCK_TYPES = {
    "hero",
    "section_heading",
    "heading",
    "paragraph",
    "callout",
    "note",
    "image",
    "video",
    "table",
    "pdf_viewer",
    "download",
    "code_block",
    "mermaid",
    "math_equation",
    "html_embed",
    "button",
    "quiz",
    "poll",
    "tabs",
    "accordion",
    "timeline",
    "mqtt_chart",
    "mqtt_value",
    "mqtt_gauge",
    "sensor_feed",
    "sim_electronics",
    "sim_physics",
    "sim_embedded",
    "sim_signal",
    "sim_weather",
    "sim_control",
    "serial_monitor",
    "procedure",
    # The builder offered these five, but saving them failed with 422 until
    # roadmap P1-1; tests/test_block_contract.py now keeps the two in step.
    "carousel",
    "flashcard_deck",
    "image_hotspot",
    "comparison_table",
    "annotated_code",
}


class BlockGrid(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    w: int = Field(ge=1, le=12)
    h: int = Field(ge=1)


class BlockIn(BaseModel):
    id: str
    type: str
    grid: BlockGrid
    display_order: int = Field(ge=0)
    visible: bool = True
    style: dict[str, Any] | None = None
    props: dict[str, Any] = Field(default_factory=dict)
    children: list[BlockIn] = Field(default_factory=list["BlockIn"])

    @field_validator("type")
    @classmethod
    def type_must_be_known(cls, v: str) -> str:
        if v not in KNOWN_BLOCK_TYPES:
            raise ValueError(f"Unknown block type: {v!r}")
        return v

    @field_validator("style", mode="before")
    @classmethod
    def style_must_be_the_builders(cls, v: Any) -> Any:
        return own_style(v)

    @field_validator("id")
    @classmethod
    def id_must_be_plain(cls, v: str) -> str:
        check_block_id(v)  # Security model TH-65
        return v

    @model_validator(mode="after")
    def addresses_must_be_safe(self) -> BlockIn:
        # Links, video and simulation addresses (Security model TH-61).
        check_block_addresses(self.type, self.props)
        return self

    @model_validator(mode="after")
    def props_must_be_safe(self) -> BlockIn:
        # Prop names and element names that would put the author's markup in
        # the page (TH-63, TH-64).
        check_block_props(self.type, self.props)
        return self

    @model_validator(mode="after")
    def poll_must_be_bounded(self) -> BlockIn:
        if self.type == "poll":
            for name in ("options", "choices"):
                options: Any | list[Any] = self.props.get(name)
                if is_list(options) and len(options) > MAX_OPTIONS:
                    raise ValueError(f"Poll: at most {MAX_OPTIONS} options")
        return self


# MongoDB stores at most 180 levels of objects and lists in a document, and
# refused a deeper tree with an error the author saw as a server fault. A block
# inside another adds two levels; the builder's own trees have fewer than 20.
MAX_NESTING = 150


def _check_nesting(value: Any) -> None:
    """Level by level, not by recursion: the tree may be deeper than Python can
    recurse, and this runs before anything else has looked at it."""
    level: list[Any] = [value]
    for _ in range(MAX_NESTING):
        level = [
            item
            for container in level
            for item in (container.values() if is_dict(container) else container)
            if isinstance(item, (dict, list))
        ]
        if not level:
            return
    raise ValueError(f"The page is nested more than {MAX_NESTING} levels deep")


class PageTreeIn(BaseModel):
    schema_version: str = "1.0"
    canvas_max_width: str | None = None
    layout: list[BlockIn] = Field(default_factory=list[BlockIn])
    # How the version was saved, sent as "_save_type" and "_label" and never
    # stored in the tree (see tree_doc). A client can't mark its own save as
    # "published", the type the version panel shows for a published version.
    save_type: Literal["autosave", "manual"] = Field("autosave", alias="_save_type")
    label: str | None = Field(None, alias="_label", max_length=200)
    # The version this page was made from, as X-Page-Version named it
    base_version_id: str | None = Field(None, alias="_base_version_id", max_length=64)

    # Any other top-level key is dropped, not stored: the readers get only the
    # three keys above, whatever a client sends (Security model TH-65).
    model_config = {"extra": "ignore"}

    def tree_doc(self) -> dict[str, Any]:
        """The tree as it is stored in a version."""
        return self.model_dump(exclude={"save_type", "label", "base_version_id"})

    @field_validator("layout", mode="before")
    @classmethod
    def nesting_must_be_bounded(cls, v: Any) -> Any:
        if is_list(v):
            _check_nesting(v)
        return v

    @field_validator("layout")
    @classmethod
    def annotations_must_be_bounded(cls, v: list[BlockIn]) -> list[BlockIn]:
        _check_annotated_code(v)
        return v


# An annotated_code block's viewer writes one CSS rule per annotated line into
# a <style> element, with the annotation's colour in it. Line numbers without
# a bound could make every reader's browser build millions of rules, and a
# colour that isn't #rrggbb could add CSS to the whole page (Security model
# TH-13). The builder's panel only produces whole numbers and #rrggbb colours.
MAX_ANNOTATIONS = 100
MAX_ANNOTATED_LINE = 5000
MAX_ANNOTATED_SPAN = 500
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_ANNOTATION_RULE = (
    f"each annotation needs whole line numbers from 1 to {MAX_ANNOTATED_LINE}, "
    f"covering at most {MAX_ANNOTATED_SPAN} lines, and a colour like #3b82f6"
)


def _whole(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def _hex_colour(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 7
        and value[0] == "#"
        and set(value[1:]) <= _HEX_DIGITS
    )


def _check_annotated_code(blocks: list[BlockIn]) -> None:
    for block in blocks:
        if block.type == "annotated_code":
            annotations: Any | list[Any] = block.props.get("annotations") or []
            if not is_list(annotations) or len(annotations) > MAX_ANNOTATIONS:
                raise ValueError(
                    f"Annotated code: at most {MAX_ANNOTATIONS} annotations"
                )
            for a in annotations:
                if not is_dict(a):
                    raise ValueError(f"Annotated code: {_ANNOTATION_RULE}")
                start, end = a.get("line_start"), a.get("line_end")
                end = start if end is None else end
                colour = a.get("color")
                if not (
                    _whole(start)
                    and _whole(end)
                    and 1 <= start <= end <= MAX_ANNOTATED_LINE
                    and end - start < MAX_ANNOTATED_SPAN
                    and (colour is None or _hex_colour(colour))
                ):
                    raise ValueError(f"Annotated code: {_ANNOTATION_RULE}")
        _check_annotated_code(block.children)
