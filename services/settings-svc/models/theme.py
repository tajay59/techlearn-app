# pyright: strict
"""What the site theme accepts: the brand colour in light and dark mode, the
corner radius and the site font (Design Brief 3.2 and 3.3; DD-2, DD-3, DD-9).

The Theme page checks the same rules before it saves (the web app's
utils/brandTheme.ts); tests/contracts/theme.json holds both to one list. Only
what is sent is checked: a theme saved before these rules is still served as it
is, and the web app reads it.
"""

import re
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, Field

HEX = re.compile(r"#[0-9a-fA-F]{6}")
# WCAG 2.1 AA for normal text
MIN_CONTRAST = 4.5

# The surfaces the brand colour is read on, and the text that is read on it.
WHITE = "#ffffff"
SURFACE_LIGHT = "#f8f9fb"  # --b-surface
SURFACES_DARK = ("#0f1217", "#161a21", "#1b2028")  # page, card, chip
INK = "#0e1116"  # --b-ink in light mode: the text on the dark brand colour

RADII = ("0px", "3px", "6px", "10px", "16px", "24px")
# Sans-serif fonts that suit the design. The web app serves the files.
FONTS = (
    "Geist, system-ui, sans-serif",
    '"Inter", system-ui, sans-serif',
    '"IBM Plex Sans", system-ui, sans-serif',
    '"Source Sans 3", system-ui, sans-serif',
    '"Public Sans", system-ui, sans-serif',
)

# The web app reads brand_primary, brand_primary_dark, border_radius and
# font_family. The others are kept because releases up to 0.14 read them.
DEFAULT_THEME: dict[str, Any] = {
    "brand_primary": "#133250",
    "brand_secondary": "#34a853",
    "brand_accent": "#fbbc04",
    "background": "#ffffff",
    "surface": "#f8f9fa",
    "text_primary": "#202124",
    "text_secondary": "#5f6368",
    "font_family": FONTS[0],
    "border_radius": "6px",
    "hero_bg": "#1a1a2e",
    "code_theme": "tomorrow",
}


def _luminance(colour: str) -> float:
    def linear(at: int) -> float:
        c = int(colour[at : at + 2], 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * linear(1) + 0.7152 * linear(3) + 0.0722 * linear(5)


def contrast(a: str, b: str) -> float:
    """The WCAG contrast ratio of two #rrggbb colours."""
    darker, lighter = sorted((_luminance(a), _luminance(b)))
    return (lighter + 0.05) / (darker + 0.05)


def _reads_on(colour: str, *others: str) -> bool:
    if not HEX.fullmatch(colour):
        raise ValueError("Give the colour as #rrggbb.")
    return all(contrast(colour, other) >= MIN_CONTRAST for other in others)


def _brand_light(colour: str) -> str:
    if not _reads_on(colour, WHITE, SURFACE_LIGHT):
        raise ValueError(
            "This brand colour is too light: white text on it, and the colour as "
            "text on the page, need a contrast of at least 4.5:1."
        )
    return colour


def _brand_dark(colour: str) -> str:
    if not _reads_on(colour, *SURFACES_DARK, INK):
        raise ValueError(
            "This brand colour is too dark for dark mode: dark text on it, and the "
            "colour as text on dark surfaces, need a contrast of at least 4.5:1."
        )
    return colour


def _radius(value: str) -> str:
    if value not in RADII:
        raise ValueError(f"Choose one of these radii: {', '.join(RADII)}.")
    return value


def _font(value: str) -> str:
    if value not in FONTS:
        raise ValueError(f"Choose one of these fonts: {'; '.join(FONTS)}.")
    return value


class ThemeUpdate(BaseModel):
    brand_primary: Annotated[str, AfterValidator(_brand_light)] | None = Field(
        None, description="The brand colour in light mode, `#rrggbb`."
    )
    brand_primary_dark: Annotated[str, AfterValidator(_brand_dark)] | None = Field(
        None,
        description="The brand colour in dark mode, `#rrggbb`, if an admin chose "
        "one. Without it the web app derives it from `brand_primary`.",
    )
    brand_secondary: str | None = None
    brand_accent: str | None = None
    background: str | None = None
    surface: str | None = None
    text_primary: str | None = None
    text_secondary: str | None = None
    font_family: Annotated[str, AfterValidator(_font)] | None = None
    border_radius: Annotated[str, AfterValidator(_radius)] | None = None
    hero_bg: str | None = None
    code_theme: str | None = None
