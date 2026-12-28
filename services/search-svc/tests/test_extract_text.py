"""Search text from block props (kafka/extract.py): the five block types
accepted since roadmap P1-1, and only the words in list items, not their IDs,
asset IDs, addresses or colours."""

from kafka.extract import extract_text


def block(block_type, props):
    return {"type": block_type, "props": props, "children": []}


def words(text):
    return set(text.split())


def test_the_five_new_types_are_searchable():
    tree = {
        "layout": [
            block(
                "carousel",
                {
                    "slides": [
                        {
                            "id": "s1",
                            "caption": "Soldering a header",
                            "alt": "Iron on a pin",
                        }
                    ]
                },
            ),
            block(
                "flashcard_deck",
                {
                    "title": "Ohm's law",
                    "cards": [
                        {"id": "c1", "front": "Resistance", "back": "Volts over amps"}
                    ],
                },
            ),
            block(
                "image_hotspot",
                {
                    "alt": "ESP32 DevKit pinout",
                    "pins": [
                        {
                            "id": "p1",
                            "label": "Capacitor",
                            "description": "Smooths the supply",
                        }
                    ],
                },
            ),
            block(
                "comparison_table",
                {
                    "title": "Boards",
                    "columns": [{"id": "a", "label": "ESP32"}],
                    "rows": [
                        {
                            "id": "r",
                            "label": "Wi-Fi",
                            "cells": [{"value": "Built in", "highlight": "best"}],
                        }
                    ],
                },
            ),
            block(
                "annotated_code",
                {
                    "filename": "blink.ino",
                    "code": "digitalWrite(LED, HIGH)",
                    "annotations": [{"id": "n1", "label": "Turns the LED on"}],
                },
            ),
        ]
    }
    text = extract_text(tree)
    for phrase in [
        "Soldering a header",
        "Iron on a pin",
        "ESP32 DevKit pinout",
        "blink.ino",
        "Ohm's law",
        "Volts over amps",
        "Smooths the supply",
        "ESP32",
        "Wi-Fi",
        "Built in",
        "digitalWrite(LED, HIGH)",
        "Turns the LED on",
    ]:
        assert phrase in text


def test_list_items_give_their_words_not_their_ids_addresses_or_colours():
    tree = {
        "layout": [
            block(
                "carousel",
                {
                    "slides": [
                        {
                            "id": "slide-7f3a",
                            "assetId": "a1b2c3",
                            "src": "/media/a1b2c3",
                            "avatarAssetId": "d4e5f6",
                            "caption": "Breadboard",
                        }
                    ]
                },
            ),
            block(
                "image_hotspot",
                {
                    "pins": [
                        {
                            "id": "pin-9",
                            "x": 40,
                            "y": 60,
                            "label": "Resistor",
                            "color": "#22c55e",
                            "image_asset_id": "g7h8i9",
                        }
                    ]
                },
            ),
            block(
                "comparison_table",
                {
                    "columns": [
                        {
                            "id": "col-1",
                            "label": "Uno",
                            "badge": "Popular",
                            "badge_color": "#f59e0b",
                        }
                    ],
                    "rows": [
                        {
                            "id": "row-1",
                            "label": "Flash",
                            "cells": [{"value": "32 KB", "highlight": "worst"}],
                        }
                    ],
                },
            ),
            block(
                "annotated_code",
                {
                    "annotations": [
                        {
                            "id": "note-1",
                            "line_start": 3,
                            "label": "Loop",
                            "color": "#3b82f6",
                        }
                    ]
                },
            ),
            block(
                "timeline",
                {
                    "events": [
                        {
                            "id": "ev-1",
                            "title": "Prototype",
                            "dot_color": "#ef4444",
                            "dot_size": "small",
                            "icon": "mdi-flag",
                        }
                    ]
                },
            ),
            block(
                "quiz",
                {
                    "questions": [
                        {
                            "id": "q-1",
                            "question_text": "Unit of resistance?",
                            "type": "single",
                            "options": [{"id": "o-1", "text": "Ohm", "correct": True}],
                        }
                    ]
                },
            ),
            # Shapes other blocks use, for when they are indexed too.
            block(
                "timeline",
                {
                    "events": [
                        {
                            "title": "Assembly",
                            "callout_type": "warning",
                            "calloutType": "tip",
                            "imageId": "j1k2",
                            "embed_url": "https://example.com/v",
                            "blockIds": ["blk-1", "blk-2"],
                        }
                    ]
                },
            ),
        ]
    }
    found = words(extract_text(tree))
    for expected in [
        "Breadboard",
        "Resistor",
        "Uno",
        "Popular",
        "Flash",
        "32",
        "KB",
        "Loop",
        "Prototype",
        "Ohm",
        "Assembly",
    ]:
        assert expected in found
    for noise in [
        "slide-7f3a",
        "a1b2c3",
        "/media/a1b2c3",
        "d4e5f6",
        "pin-9",
        "#22c55e",
        "g7h8i9",
        "col-1",
        "#f59e0b",
        "row-1",
        "worst",
        "note-1",
        "#3b82f6",
        "ev-1",
        "#ef4444",
        "small",
        "mdi-flag",
        "q-1",
        "single",
        "o-1",
        "warning",
        "tip",
        "j1k2",
        "https://example.com/v",
        "blk-1",
        "blk-2",
    ]:
        assert noise not in found


def test_plain_text_props_are_unchanged():
    tree = {
        "layout": [
            block("heading", {"text": "Getting started"}),
            {
                "type": "section",
                "props": {},
                "children": [block("paragraph", {"text": "Wire the LED"})],
            },
        ]
    }
    assert extract_text(tree) == "Getting started Wire the LED"


def test_hidden_blocks_and_removed_tabs_cannot_be_found():
    seen = {"id": "a", **block("paragraph", {"text": "Resistor"})}
    gone = {"id": "b", **block("paragraph", {"text": "Leftover"})}
    tabs = block("tabs", {"tabs": [{"id": "t", "label": "One", "blockIds": ["a"]}]})
    hidden = {**block("heading", {"text": "Draft"}), "visible": False}
    tree = {"layout": [hidden, {**tabs, "children": [seen, gone]}]}
    assert words(extract_text(tree)) == {"Resistor"}
