"""What a block's `style` may set: the builder's own settings, nothing else.

The page puts these on the box around the block, so any other CSS property is
left out when a page is saved or restored. It is dropped, not refused: a page
that was stored before this rule can still be saved. The viewer leaves the same
names out (frontend/src/utils/blockStyle.ts), for the pages that are stored
already; tests/contracts/block-style.json keeps the two in step.
"""

# pyright: strict
from __future__ import annotations

from typing import Any

from techlearn_common.narrow import is_dict

STYLE_NAMES = frozenset(
    {
        "width",
        "height",
        "minHeight",
        "fontFamily",
        "fontSize",
        "color",
        "fontWeight",
        "backgroundColor",
        "backgroundImage",
        "backgroundSize",
        "backgroundPosition",
        "borderRadius",
        "borderTopLeftRadius",
        "borderTopRightRadius",
        "borderBottomRightRadius",
        "borderBottomLeftRadius",
        "border",
        "borderWidth",
        "borderStyle",
        "borderColor",
        "padding",
        "paddingTop",
        "paddingRight",
        "paddingBottom",
        "paddingLeft",
        "margin",
        "marginTop",
        "marginRight",
        "marginBottom",
        "marginLeft",
        "display",
        "flexDirection",
        "flexWrap",
        "justifyContent",
        "alignItems",
        "alignContent",
        "gap",
        "columnGap",
        "rowGap",
        "flexGrow",
        "flexShrink",
        "flexBasis",
        "alignSelf",
        "order",
    }
)


def own_style(style: Any) -> Any:
    """The style with only what may be set. Anything but an object is returned
    as it is, for the model to refuse."""
    if not is_dict(style):
        return style
    return {
        name: value
        for name, value in style.items()
        if name in STYLE_NAMES
        and (value is None or isinstance(value, (str, int, float)))
    }
