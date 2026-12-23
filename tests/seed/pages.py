"""The pages of the seed's tutorials: one with every block type, one saved at
each older schema version, and a short one for the rest.

Kept apart from seed.py because it is only data. The names of the props are the
ones the builder's panels write today (tests/contracts/palette-page-tree.json
lists the block types), except in OLDER_PAGES, which has the names each version
used before frontend/src/utils/blockMigrations.ts renamed them.
"""

from __future__ import annotations

SCHEMA_VERSION = "1.8"


def block(
    block_id: str, kind: str, props: dict, children: list[dict] | None = None
) -> dict:
    return {
        "id": block_id,
        "type": kind,
        "props": props,
        "children": children or [],
    }


def beside(left: dict, right: dict) -> list[dict]:
    """Two blocks side by side, each half the page wide."""
    return [{**left, "half": 0}, {**right, "half": 6}]


def page(blocks: list[dict], version: str = SCHEMA_VERSION) -> dict:
    """A page tree with the blocks one under another, full width unless they
    come from beside()."""

    def placed(items: list[dict]) -> list[dict]:
        out = []
        for order, item in enumerate(items):
            left = item.get("half")
            row = order - 1 if left else order
            out.append(
                {
                    "id": item["id"],
                    "type": item["type"],
                    "grid": {
                        "x": left or 0,
                        "y": row * 4,
                        "w": 12 if left is None else 6,
                        "h": 4,
                    },
                    "display_order": order,
                    "visible": True,
                    "props": item["props"],
                    "children": placed(item["children"]),
                }
            )
        return out

    return {"schema_version": version, "layout": placed(blocks)}


def short_page(title: str) -> dict:
    return page(
        [
            block("intro", "heading", {"text": title, "level": "h2"}),
            block(
                "text",
                "paragraph",
                {"text": f"This is the page of “{title}”, made by the seed."},
            ),
        ]
    )


def long_page(title: str) -> dict:
    """Several screens of text, for the tests of the reading position: ten
    parts, so that each is a tenth of the way."""
    text = (
        "A resistor limits the current. Read its colour bands, compare them with "
        "the table, and check the value with a meter before you place it. "
    )
    return page(
        [
            block(f"part-{n}", "paragraph", {"text": f"{title}, part {n}. {text * 8}"})
            for n in range(1, 11)
        ]
    )


def live_page(broker: str, topic: str) -> dict:
    """Live data and nothing from another site."""
    live = {"brokerId": broker, "topic": topic}
    return page(
        [
            block("intro", "heading", {"text": "A live reading", "level": "h2"}),
            block(
                "value",
                "mqtt_value",
                {**live, "label": "Temperature now", "unit": "°C", "decimals": 1},
            ),
            block(
                "chart",
                "mqtt_chart",
                {**live, "title": "Temperature over time", "chartType": "line"},
            ),
        ]
    )


def every_block(picture: str, clip: str, pdf: str, broker: str, topic: str) -> dict:
    """Every block type the server accepts, each with something to see. The first
    four arguments are IDs: of the uploaded files and of the test broker."""
    live = {"brokerId": broker, "topic": topic}
    simulations = [
        ("sim_electronics", "https://www.falstad.com/circuit/circuitjs.html"),
        ("sim_physics", "https://phet.colorado.edu/sims/html/ohms-law/latest/"),
        ("sim_embedded", "https://wokwi.com/projects/new/arduino-uno"),
        ("sim_signal", "https://www.falstad.com/fourier/"),
        ("sim_weather", "https://www.geogebra.org/calculator"),
        ("sim_control", "https://circuitverse.org/simulator"),
    ]
    return page(
        [
            block(
                "hero",
                "hero",
                {
                    "title": "Every block on one page",
                    "subtitle": "The seed’s page for checking blocks",
                    "subtitleVisible": True,
                    "ctaVisible": True,
                    "cta_label": "Go to the quiz",
                    "cta_url": "#quiz",
                },
            ),
            block(
                "section",
                "section_heading",
                {"number": "01", "text": "Text blocks", "level": "h2"},
            ),
            block("heading", "heading", {"text": "A heading", "level": "h3"}),
            block(
                "paragraph",
                "paragraph",
                {"text": "A paragraph with an ohm sign, Ω, and a degree sign, °C."},
            ),
            *beside(
                block(
                    "callout",
                    "callout",
                    {
                        "variant": "warning",
                        "header": "Careful",
                        "body": "Disconnect the battery before you change the wiring.",
                    },
                ),
                block(
                    "note",
                    "note",
                    {
                        "variant": "tip",
                        "badge": "TIP",
                        "subtitle": "Colour bands",
                        "body": "Read a resistor from the end with the closest band.",
                    },
                ),
            ),
            block(
                "image",
                "image",
                {
                    "asset_id": picture,
                    "alt": "A resistor with four colour bands",
                    "fit": "contain",
                    "caption": "A 220 ohm resistor",
                },
            ),
            block(
                "video-external",
                "video",
                {
                    "source_type": "external",
                    "embed_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    "controls": True,
                    "caption": "A video on another site",
                },
            ),
            block(
                "video-own",
                "video",
                {
                    "source_type": "asset",
                    "asset_id": clip,
                    "controls": True,
                    "caption": "Our own five-second clip",
                },
            ),
            block(
                "table",
                "table",
                {
                    "caption": "Resistor values",
                    "columns": [
                        {"key": "colour", "label": "Colour"},
                        {"key": "digit", "label": "Digit", "align": "right"},
                    ],
                    "rows": [
                        {"colour": "Red", "digit": "2"},
                        {"colour": "Brown", "digit": "1"},
                        {"colour": "Violet", "digit": "7"},
                    ],
                    "sortable": True,
                },
            ),
            block(
                "pdf",
                "pdf_viewer",
                {
                    "asset_id": pdf,
                    "initial_page": 1,
                    "zoom": 100,
                    "show_toolbar": True,
                    "allow_download": True,
                    "caption": "The datasheet",
                },
            ),
            block(
                "download",
                "download",
                {
                    "asset_id": pdf,
                    "label": "Download the datasheet",
                    "description": "One page",
                    "filename": "datasheet.pdf",
                },
            ),
            block(
                "carousel",
                "carousel",
                {
                    "slides": [
                        {
                            "id": "slide-1",
                            "assetId": picture,
                            "alt": "The resistor, first slide",
                            "caption": "First slide",
                        },
                        {
                            "id": "slide-2",
                            "assetId": picture,
                            "alt": "The resistor, second slide",
                            "caption": "Second slide",
                        },
                    ],
                    "direction": "horizontal",
                    "carouselHeight": "300px",
                    "showArrows": True,
                    "showDelimiters": True,
                    "cycle": False,
                },
            ),
            block(
                "code",
                "code_block",
                {
                    "language": "python",
                    "code": "volts = 5\nohms = 220\nprint(volts / ohms)",
                    "filename": "ohm.py",
                    "line_numbers": True,
                    "copy_button": True,
                    "theme": "dark-plus",
                },
            ),
            block(
                "annotated",
                "annotated_code",
                {
                    "language": "cpp",
                    "code": "void setup() {\n  pinMode(13, OUTPUT);\n}",
                    "filename": "blink.ino",
                    "theme": "dark-plus",
                    "line_numbers": True,
                    "annotation_style": "sidebar",
                    "annotations": [
                        {
                            "id": "note-1",
                            "line_start": 2,
                            "line_end": 2,
                            "label": "The LED pin",
                            "description": "Pin 13 drives the LED on the board.",
                            "color": "#c4a000",
                        }
                    ],
                },
            ),
            block(
                "serial",
                "serial_monitor",
                {
                    "lines": [
                        {"id": "line-1", "text": "Boot complete"},
                        {"id": "line-2", "text": "Temperature 28.4"},
                    ],
                    "baud_rate": 9600,
                    "typewriter": False,
                    "auto_play": False,
                    "show_toolbar": True,
                    "height": "200px",
                    "theme": "dark",
                },
            ),
            block(
                "mermaid",
                "mermaid",
                {"diagram_source": "graph TD\n  Sensor --> Broker\n  Broker --> Chart"},
            ),
            block(
                "math",
                "math_equation",
                {
                    "latex_source": "V = I R",
                    "display_mode": True,
                    "caption": "Ohm’s law",
                },
            ),
            block(
                "html",
                "html_embed",
                {
                    "html": '<button id="add">Add one</button> <output id="n">0</output>',
                    "css": "output { font-weight: bold; }",
                    "js": (
                        "document.getElementById('add').onclick = () => {"
                        " const n = document.getElementById('n');"
                        " n.textContent = Number(n.textContent) + 1 }"
                    ),
                    "height": "120px",
                },
            ),
            block(
                "quiz",
                "quiz",
                {
                    "title": "Check yourself",
                    "pass_score": 70,
                    "show_answers": True,
                    "retry": True,
                    "questions": [
                        {
                            "id": "q1",
                            "question_text": "What is the unit of resistance?",
                            "type": "single",
                            "options": [
                                {"id": "q1-a", "text": "The volt", "correct": False},
                                {"id": "q1-b", "text": "The ohm", "correct": True},
                            ],
                            "explanation": "Resistance is measured in ohms.",
                        },
                        {
                            "id": "q2",
                            "question_text": "What does a battery supply?",
                            "type": "single",
                            "options": [
                                {"id": "q2-a", "text": "A voltage", "correct": True},
                                {"id": "q2-b", "text": "A resistance"},
                            ],
                            "explanation": "A battery supplies a voltage.",
                        },
                    ],
                },
            ),
            block(
                "poll",
                "poll",
                {
                    "question": "Which board do you use?",
                    "options": ["Arduino", "Raspberry Pi", "ESP32"],
                    "show_results_after": True,
                },
            ),
            block(
                "hotspot",
                "image_hotspot",
                {
                    "asset_id": picture,
                    "alt": "The parts of a resistor",
                    "pins": [
                        {
                            "id": "pin-1",
                            "x": 30,
                            "y": 50,
                            "label": "First band",
                            "description": "The first digit",
                        }
                    ],
                    "pin_style": "numbered",
                    "tooltip_side": "auto",
                },
            ),
            block(
                "comparison",
                "comparison_table",
                {
                    "title": "Two boards",
                    "columns": [
                        {"id": "uno", "label": "Uno"},
                        {"id": "nano", "label": "Nano"},
                    ],
                    "rows": [
                        {
                            "id": "flash",
                            "label": "Flash",
                            "unit": "KB",
                            "cells": [
                                {"value": "32", "highlight": "best"},
                                {"value": "30", "highlight": None},
                            ],
                        }
                    ],
                    "show_highlight": True,
                    "show_units": True,
                },
            ),
            block(
                "flashcards",
                "flashcard_deck",
                {
                    "title": "Symbols",
                    "cards": [
                        {"id": "card-1", "front": "Ω", "back": "Ohm"},
                        {"id": "card-2", "front": "V", "back": "Volt"},
                    ],
                    "show_progress": True,
                    "show_tags": False,
                },
            ),
            block(
                "procedure",
                "procedure",
                {
                    "title": "Light the LED",
                    "steps": [
                        {
                            "id": "step-1",
                            "title": "Place the resistor",
                            "body": "Put it across the gap of the breadboard.",
                        },
                        {
                            "id": "step-2",
                            "title": "Connect the LED",
                            "body": "The long leg goes to the resistor.",
                        },
                    ],
                    "numbered": True,
                    "connector": True,
                    "allow_check_off": True,
                    "show_progress": True,
                    "persist_progress": True,
                },
            ),
            block(
                "tabs",
                "tabs",
                {
                    "tabs": [
                        {
                            "id": "tab-1",
                            "label": "Windows",
                            "blockIds": ["tab-text-1"],
                        },
                        {
                            "id": "tab-2",
                            "label": "Linux",
                            "blockIds": ["tab-text-2"],
                        },
                    ],
                    "tab_style": "underline",
                },
                [
                    block(
                        "tab-text-1",
                        "paragraph",
                        {"text": "On Windows, run the installer."},
                    ),
                    block(
                        "tab-text-2",
                        "paragraph",
                        {"text": "On Linux, use the package manager."},
                    ),
                ],
            ),
            block(
                "accordion",
                "accordion",
                {
                    "items": [
                        {
                            "id": "acc-1",
                            "title": "Why a resistor?",
                            "blockIds": ["acc-text-1"],
                        }
                    ],
                    "multiple": True,
                    "default_open": [],
                },
                [
                    block(
                        "acc-text-1",
                        "paragraph",
                        {"text": "It keeps the current low enough for the LED."},
                    )
                ],
            ),
            block(
                "timeline",
                "timeline",
                {
                    "events": [
                        {
                            "id": "event-1",
                            "title": "First light",
                            "body": "The first visible LED",
                            "opposite": "1962",
                        }
                    ],
                    "card_style": "plain",
                },
            ),
            block(
                "button",
                "button",
                {
                    "label": "See the parts",
                    "action_type": "url",
                    "url": "/shop",
                    "variant": "elevated",
                    "color": "primary",
                },
            ),
            block(
                "mqtt-chart",
                "mqtt_chart",
                {
                    **live,
                    "title": "Temperature over time",
                    "chartType": "line",
                    "windowSeconds": 60,
                },
            ),
            block(
                "mqtt-value",
                "mqtt_value",
                {**live, "label": "Temperature now", "unit": "°C", "decimals": 1},
            ),
            block(
                "mqtt-gauge",
                "mqtt_gauge",
                {
                    **live,
                    "label": "Temperature gauge",
                    "unit": "°C",
                    "min": 0,
                    "max": 50,
                },
            ),
            block(
                "sensor-feed",
                "sensor_feed",
                {
                    "brokerId": broker,
                    "topics": [topic],
                    "displayMode": "table",
                    "title": "Readings",
                },
            ),
            *(
                block(
                    kind,
                    kind,
                    {"src": src, "title": f"Simulation: {kind[4:]}", "height": "300px"},
                )
                for kind, src in simulations
            ),
        ]
    )


# The one block each step of blockMigrations.ts changes, as that version saved it.
OLDER_PAGES: dict[str, list[dict]] = {
    "1.0": [
        block("math", "math_equation", {"latex": "P = V I", "displayMode": True}),
        block("mermaid", "mermaid", {"diagram": "graph TD\n  Old --> New"}),
        block(
            "code",
            "code_block",
            {
                "language": "python",
                "code": "print('old page')",
                "line_numbers": True,
                "copy_button": True,
            },
        ),
    ],
    "1.1": [
        block(
            "quiz",
            "quiz",
            {
                "title": "An old quiz",
                "passScore": 50,
                "showAnswers": True,
                "allowRetry": True,
                "questions": [
                    {
                        "id": "q1",
                        "question_text": "Is this page old?",
                        "type": "single",
                        "options": [
                            {"id": "a", "text": "Yes", "correct": True},
                            {"id": "b", "text": "No", "correct": False},
                        ],
                    }
                ],
            },
        )
    ],
    "1.2": [
        block(
            "hero",
            "hero",
            {
                "title": "An old title",
                "subtitle": "Styled the old way",
                "subtitleVisible": True,
                "titleStyle": {"fontSize": "40px", "textAlign": "center"},
                "subtitleStyle": {"fontSize": "18px"},
            },
        )
    ],
    "1.3": [
        block(
            "poll",
            "poll",
            {
                "question": "An old poll?",
                "options": ["Yes", "No"],
                "showResults": True,
            },
        )
    ],
    "1.4": [
        block(
            "tabs",
            "tabs",
            {
                "tab_labels": ["Old tab one", "Old tab two"],
                "defaultTab": 0,
                "tabStyle": "pills",
            },
        )
    ],
    "1.5": [
        block(
            "accordion",
            "accordion",
            {
                "items": [{"id": "item-1", "title": "An old question"}],
                "defaultOpen": 0,
                "flush": True,
            },
        )
    ],
    "1.6": [
        block(
            "timeline",
            "timeline",
            {
                "layout": "left",
                "connectorStyle": "solid",
                "showDots": True,
                "events": [
                    {
                        "id": "event-1",
                        "title": "An old event",
                        "color": "red",
                        "date": "2020",
                        "description": "Written before the timeline changed",
                    }
                ],
            },
        )
    ],
    "1.7": [
        block(
            "button",
            "button",
            {
                "label": "An old button",
                "actionType": "url",
                "url": "/learn",
                "newTab": False,
                "style": "danger",
                "size": "lg",
            },
        )
    ],
}


def older_page(version: str) -> dict:
    marker = block(
        "marker", "paragraph", {"text": f"Saved at schema version {version}."}
    )
    return page([marker, *OLDER_PAGES[version]], version)
