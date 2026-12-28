#!/usr/bin/env python3
"""Add the 20 example tutorials (electronics, IoT, MQTT, algorithms).

Run it inside the tutorial-svc container, which has the database settings and
checks each page tree as a save from the builder is checked. It has two modes:

On a live site, submit them for review by an author, editor or admin. A
tutorial whose address already exists is left alone, and nothing is deleted.
Without --apply it only shows what it would do:

    docker exec -i techlearn-tutorial-svc python - --author <username> < seed_tutorials.py
    docker exec -i techlearn-tutorial-svc python - --author <username> --apply < seed_tutorials.py

For development only, replace each tutorial with the same address and publish
it straight away (never on a site with real tutorials):

    docker exec -i techlearn-tutorial-svc python - --dev < seed_tutorials.py

Run elsewhere, it needs MONGO_URI (and DB_NAME if not "techlearn") in the
environment; it has no default address or password.
"""

import os
import re
import sys
from datetime import UTC, datetime

from bson import ObjectId
from pymongo import MongoClient

sys.path.insert(0, "/app")  # tutorial-svc's code, when run in its container
try:
    from config import settings
    from models.page_tree import PageTreeIn
except ImportError:
    settings = PageTreeIn = None

MONGO_URI = os.environ.get("MONGO_URI") or (settings.mongo_uri if settings else "")
DB_NAME = os.environ.get("DB_NAME") or (
    settings.mongo_db_name if settings else "techlearn"
)


def slugify(t):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", t.lower())).strip("-")


# ── The tutorials below are written in a short form; the viewer's blocks
# (frontend/src/components/viewer/blocks) read other names. scripts/data/
# home_tracks_2026_12.py converts the same way for its tutorials.

# Blocks left out: their pictures (/images/...) don't exist, and the live-data
# and simulation blocks need a broker or a simulation address this file can't
# give. The text around each one still explains it.
SKIPPED = {
    "image",
    "sim_electronics",
    "sim_signal",
    "sim_control",
    "mqtt_chart",
    "mqtt_value",
    "mqtt_gauge",
    "sensor_feed",
}


def _new_id():
    return str(ObjectId())


def _markdown(html):
    """The few tags the text below uses, as the Markdown a paragraph block reads."""
    for tag, mark in (("code", "`"), ("strong", "**"), ("em", "*")):
        html = re.sub(
            rf"<{tag}>(.*?)</{tag}>",
            lambda m, mark=mark: f"{mark}{m.group(1)}{mark}",
            html,
        )
    html = re.sub(r"<li>(.*?)</li>", lambda m: f"\n- {m.group(1)}", html)
    return re.sub(r"</?(p|ul|ol)>", "", html).strip()


def _block(kind, props, y=0, h=4, order=0, children=None):
    return {
        "id": _new_id(),
        "type": kind,
        "grid": {"x": 0, "y": y, "w": 12, "h": h},
        "display_order": order,
        "visible": True,
        "style": None,
        "props": props,
        "children": children or [],
    }


def _table(headers, rows):
    keys = [f"c{i}" for i in range(len(headers))]
    return {
        "columns": [
            {"key": k, "label": label} for k, label in zip(keys, headers, strict=True)
        ],
        "rows": [dict(zip(keys, row, strict=False)) for row in rows],
        "bordered": True,
    }


def _accordion(pairs):
    items, children = [], []
    for title, body in pairs:
        child = _block("paragraph", {"text": body})
        children.append(child)
        items.append({"id": _new_id(), "title": title, "blockIds": [child["id"]]})
    return {"items": items, "multiple": True}, children


def viewer_block(kind, props):
    """(type, props, children) as the viewer reads them."""
    if kind == "hero":
        return (
            kind,
            {
                "title": props.get("title", ""),
                "subtitle": props.get("subtitle", ""),
                "subtitleVisible": True,
            },
            [],
        )  # a missing Boolean prop reads as false
    if kind == "callout" and "title" in props:
        # The callout shows a short badge, not a title: the title leads the text.
        return (
            kind,
            {
                "variant": props.get("variant", "info"),
                "body": f"**{props['title']}.** {props['body']}",
            },
            [],
        )
    if kind == "paragraph" and "html" in props:
        return kind, {"text": _markdown(props["html"])}, []
    if kind == "table" and "headers" in props:
        return kind, _table(props["headers"], props["rows"]), []
    if kind == "comparison_table":
        # Its rows have no labels, so it reads best as a plain table.
        return "table", _table(props["columns"], props["rows"]), []
    if kind == "procedure":  # step text is plain, not Markdown
        return (
            kind,
            {
                "steps": [
                    {
                        "title": st["title"],
                        "body": st["body"].replace("`", "").replace("**", ""),
                    }
                    for st in props["steps"]
                ]
            },
            [],
        )
    if kind == "quiz":  # plain text too
        return (
            kind,
            {
                "questions": [
                    {
                        "question_text": q["q"].replace("`", ""),
                        "options": [
                            {"text": o.replace("`", ""), "correct": i == q["answer"]}
                            for i, o in enumerate(q["options"])
                        ],
                    }
                    for q in props["questions"]
                ]
            },
            [],
        )
    if kind == "tabs":
        tabs, children = [], []
        for tab in props["tabs"]:
            content = dict(tab["content"])
            ckind, cprops, cchildren = viewer_block(content.pop("type"), content)
            child = _block(ckind, cprops, children=cchildren)
            children.append(child)
            tabs.append(
                {"id": _new_id(), "label": tab["label"], "blockIds": [child["id"]]}
            )
        return kind, {"tabs": tabs}, children
    if kind == "accordion":
        props, children = _accordion([(i["title"], i["body"]) for i in props["items"]])
        return kind, props, children
    if kind == "carousel":  # its pictures don't exist: the slides' text, folded
        props, children = _accordion(
            [(sl["title"], sl["body"]) for sl in props["slides"]]
        )
        return "accordion", props, children
    if kind == "image_hotspot":  # nor does its picture: the pins' text
        props, children = _accordion(
            [(h["label"], h["body"]) for h in props["hotspots"]]
        )
        return "accordion", props, children
    if kind == "mermaid":
        return (
            kind,
            {"diagram_source": props["code"], "caption": props.get("caption", "")},
            [],
        )
    if kind == "timeline":
        return (
            kind,
            {
                "events": [
                    {"id": _new_id(), "title": e["title"], "body": e["body"]}
                    for e in props["items"]
                ]
            },
            [],
        )
    if kind == "flashcard_deck":
        return kind, {"cards": [{"id": _new_id(), **c} for c in props["cards"]]}, []
    if kind == "annotated_code":
        return (
            kind,
            {
                "code": props["code"],
                "language": props["language"],
                "annotations": [
                    {
                        "id": _new_id(),
                        "line_start": a["line"],
                        "label": a["note"],
                        "color": "#133250",
                    }
                    for a in props["annotations"]
                ],
            },
            [],
        )
    if kind == "serial_monitor":
        # Example output, as the sketch prints it
        return (
            kind,
            {
                "baud_rate": props.get("baud_rate", 115200),
                "lines": [{"id": _new_id(), "text": t} for t in props.get("lines", [])],
            },
            [],
        )
    return kind, props, []


def blocks(layout):
    """Stack the blocks down the page, as the builder does, in the viewer's form."""
    kept = [b for b in layout if b["type"] not in SKIPPED]
    # A heading whose blocks were all left out would stand over nothing.
    kept = [
        b
        for i, b in enumerate(kept)
        if b["type"] != "section_heading"
        or (i + 1 < len(kept) and kept[i + 1]["type"] != "section_heading")
    ]
    result, y, section = [], 0, 0
    for b in kept:
        b = dict(b)
        kind = b.pop("type")
        h = b.pop("h", 4)
        kind, props, children = viewer_block(kind, b.get("content", {}))
        if (
            kind == "section_heading"
        ):  # numbered in order; the viewer shows "01" for each otherwise
            section += 1
            props = {**props, "number": f"{section:02d}"}
        result.append(_block(kind, props, y, h, len(result), children))
        y += h
    return result


def tut(
    title,
    subtitle,
    description,
    category,
    tags,
    difficulty,
    mins,
    layout,
    now,
    author_id,
):
    slug = slugify(title)
    tut_id = ObjectId()
    ver_id = ObjectId()
    return {
        "tutorial": {
            "_id": tut_id,
            "slug": slug,
            "title": title,
            "subtitle": subtitle,
            "description": description,
            "category": category,
            "tags": tags,
            "author_id": author_id,
            "status": "published",
            "current_version_id": ver_id,
            "published_version_id": ver_id,
            "search_text": f"{title} {subtitle} {description} {' '.join(tags)}",
            "metadata": {
                "difficulty": difficulty,
                "read_time_minutes": mins,
            },
            "workflow": {},
            "interactivity_rules": [],
            "created_at": now,
            "updated_at": now,
            "published_at": now,
        },
        "version": {
            "_id": ver_id,
            "tutorial_id": tut_id,
            "version_number": 1,
            "label": "Initial draft",
            "type": "manual",
            "created_by": author_id,
            "created_at": now,
            "page_tree": {
                "schema_version": "1.8",  # blockMigrations.ts: the shapes written here
                "canvas_max_width": None,
                "layout": blocks(layout),
            },
        },
    }


# ── Tutorial 1: Ohm's Law ────────────────────────────────────────────────────
def t1(now, aid):
    return tut(
        title="Ohm's Law: The Foundation of Circuit Analysis",
        subtitle="Understand the relationship between voltage, current, and resistance",
        description="A comprehensive introduction to Ohm's Law with worked examples, the power formulas and a short quiz.",
        category="Electronics Basics",
        tags=["ohm's law", "voltage", "current", "resistance", "circuits"],
        difficulty="beginner",
        mins=25,
        layout=[
            # OPENART PROMPT: Photorealistic 3D render of a simple electric circuit with a battery, resistor, ammeter, and voltmeter connected with copper wires on a white background, labeled diagram style, educational illustration
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Ohm's Law",
                    "subtitle": "The cornerstone of electronics: V = IR",
                    "image_url": "/images/ohms-law-hero.jpg",
                    "overlay_opacity": 0.45,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "What is Ohm's Law?"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Ohm's Law, formulated by Georg Simon Ohm in 1827, states that the current through a conductor between two points is directly proportional to the voltage across the two points and inversely proportional to the resistance between them. It is one of the most fundamental relationships in electrical engineering.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "V = IR",
                    "caption": "Voltage equals current times resistance",
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "info",
                    "title": "Variables",
                    "body": "**V** = Voltage (Volts, V)  |  **I** = Current (Amperes, A)  |  **R** = Resistance (Ohms, Ω)",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Rearranging the Formula"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>Ohm's Law can be rearranged to solve for any of the three variables when the other two are known:</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "I = \\frac{V}{R} \\qquad R = \\frac{V}{I}",
                    "caption": "Derived forms of Ohm's Law",
                },
            },
            {
                "type": "table",
                "h": 6,
                "content": {
                    "headers": ["Find", "Formula", "Example"],
                    "rows": [
                        ["Voltage (V)", "V = I × R", "I=2A, R=5Ω → V=10V"],
                        ["Current (I)", "I = V / R", "V=12V, R=4Ω → I=3A"],
                        ["Resistance (R)", "R = V / I", "V=9V, I=0.5A → R=18Ω"],
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Interactive Simulation"},
            },
            {
                "type": "sim_electronics",
                "h": 10,
                "content": {
                    "circuit": "ohms_law_basic",
                    "controls": ["voltage_slider", "resistance_slider"],
                    "show_ammeter": True,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Power and Ohm's Law"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>Combining Ohm's Law with the power formula P=VI yields two additional useful expressions:</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "P = IV = I^2 R = \\frac{V^2}{R}",
                    "caption": "Power dissipated in a resistor",
                },
            },
            # OPENART PROMPT: Clean infographic showing the Ohm's Law triangle (V on top, I and R on bottom) with color-coded arrows, modern flat design, blue and orange color scheme on white background
            {
                "type": "image",
                "h": 5,
                "content": {
                    "url": "/images/ohms-law-triangle.png",
                    "alt": "Ohm's Law triangle",
                    "caption": "The Ohm's Law triangle is a memory aid for the three formulae",
                },
            },
            {
                "type": "note",
                "h": 3,
                "content": {
                    "body": "Ohm's Law applies to **linear** (ohmic) resistors. Non-linear components like diodes and transistors do not obey Ohm's Law directly."
                },
            },
            {
                "type": "quiz",
                "h": 8,
                "content": {
                    "questions": [
                        {
                            "q": "A 12 V battery is connected to a 6 Ω resistor. What is the current?",
                            "options": ["0.5 A", "2 A", "6 A", "72 A"],
                            "answer": 1,
                            "explanation": "I = V/R = 12/6 = 2 A",
                        },
                        {
                            "q": "A 100 Ω resistor carries 0.3 A. What voltage is across it?",
                            "options": ["0.003 V", "30 V", "300 V", "3 V"],
                            "answer": 1,
                            "explanation": "V = IR = 0.3 × 100 = 30 V",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 2: RC Circuits ──────────────────────────────────────────────────
def t2(now, aid):
    return tut(
        title="RC Circuits: Charging, Discharging, and Time Constants",
        subtitle="Explore how capacitors charge and discharge through resistors",
        description="Deep dive into RC circuits including exponential charge/discharge curves, the time constant τ, and applications in filters and timing circuits.",
        category="Electronics Basics",
        tags=["RC circuit", "capacitor", "time constant", "filter", "transient"],
        difficulty="intermediate",
        mins=35,
        layout=[
            # OPENART PROMPT: Technical illustration of an RC circuit schematic with a capacitor and resistor, showing exponential charge curve graph alongside, educational engineering style, clean white background with blue accents
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "RC Circuits",
                    "subtitle": "Timing, filtering, and transient behaviour",
                    "image_url": "/images/rc-circuit-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "The RC Circuit"}},
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>An RC circuit consists of a resistor (R) and capacitor (C) connected together. When a voltage is applied, the capacitor charges exponentially. This time-dependent behaviour is central to signal filtering, oscillators, and timing circuits used throughout electronics.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "v_C(t) = V_s\\left(1 - e^{-t/\\tau}\\right)",
                    "caption": "Capacitor voltage during charging (τ = RC)",
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "\\tau = RC",
                    "caption": "Time constant: time to reach 63.2% of final voltage",
                },
            },
            {
                "type": "sim_electronics",
                "h": 10,
                "content": {
                    "circuit": "rc_charge_discharge",
                    "controls": ["resistance", "capacitance", "voltage"],
                    "show_graph": True,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The Time Constant τ"},
            },
            {
                "type": "table",
                "h": 7,
                "content": {
                    "headers": ["Time", "Charge %", "Discharge %"],
                    "rows": [
                        ["1τ", "63.2%", "36.8%"],
                        ["2τ", "86.5%", "13.5%"],
                        ["3τ", "95.0%", "5.0%"],
                        ["5τ", "99.3%", "0.7%"],
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "RC Low-Pass Filter"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>An RC network forms a first-order low-pass filter. Frequencies below the cut-off are passed; frequencies above are attenuated at −20 dB/decade.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "f_c = \\frac{1}{2\\pi RC}",
                    "caption": "Cut-off frequency of an RC low-pass filter",
                },
            },
            {
                "type": "mermaid",
                "h": 6,
                "content": {
                    "code": "graph LR\n  Vin -->|R| node1\n  node1 -->|C| GND\n  node1 --> Vout\n  style node1 fill:#dbeafe",
                    "caption": "RC low-pass filter topology",
                },
            },
            {
                "type": "code_block",
                "h": 6,
                "content": {
                    "language": "python",
                    "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nR, C = 1e3, 1e-6   # 1 kΩ, 1 µF  →  τ = 1 ms\ntau = R * C\nt = np.linspace(0, 5*tau, 500)\nVc = 5 * (1 - np.exp(-t / tau))\n\nplt.plot(t*1e3, Vc)\nplt.xlabel('Time (ms)')\nplt.ylabel('Capacitor Voltage (V)')\nplt.title('RC Charging Curve')\nplt.grid(True)\nplt.show()",
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "warning",
                    "title": "Polarity matters",
                    "body": "Electrolytic capacitors are polarised. Always connect the positive terminal to the higher potential point or the capacitor may be damaged.",
                },
            },
            {
                "type": "quiz",
                "h": 6,
                "content": {
                    "questions": [
                        {
                            "q": "An RC circuit has R=10 kΩ and C=100 µF. What is τ?",
                            "options": ["1 ms", "1 s", "10 s", "100 ms"],
                            "answer": 1,
                            "explanation": "τ = RC = 10×10³ × 100×10⁻⁶ = 1 s",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 3: Introduction to MQTT ────────────────────────────────────────
def t3(now, aid):
    return tut(
        title="Introduction to MQTT: Lightweight Messaging for IoT",
        subtitle="Learn the publish-subscribe protocol behind a great many connected devices",
        description="Covers MQTT architecture, brokers, topics, QoS levels, retain flags, and hands-on examples with Python paho-mqtt and a public broker.",
        category="MQTT",
        tags=["MQTT", "IoT", "pub-sub", "broker", "paho"],
        difficulty="beginner",
        mins=30,
        layout=[
            # OPENART PROMPT: Futuristic digital illustration showing multiple IoT devices (sensor, phone, laptop, smart bulb) connected by glowing lines to a central server node labeled BROKER, dark blue background, neon green and cyan accents, network topology style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Introduction to MQTT",
                    "subtitle": "The lightweight protocol connecting the Internet of Things",
                    "image_url": "/images/mqtt-intro-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "What is MQTT?"}},
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>MQTT (Message Queuing Telemetry Transport) is a lightweight, publish-subscribe messaging protocol designed for constrained devices and low-bandwidth, high-latency networks. Originally developed by IBM in the 1990s for satellite telemetry, it is now standardised as <strong>OASIS MQTT v5.0</strong> and is the de-facto protocol for IoT deployments.</p>"
                },
            },
            {
                "type": "mermaid",
                "h": 7,
                "content": {
                    "code": "sequenceDiagram\n  participant Sensor\n  participant Broker\n  participant Dashboard\n  Sensor->>Broker: CONNECT\n  Dashboard->>Broker: SUBSCRIBE sensors/temp\n  Sensor->>Broker: PUBLISH sensors/temp 23.5\n  Broker-->>Dashboard: sensors/temp 23.5",
                    "caption": "MQTT publish-subscribe flow",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Core Concepts"}},
            {
                "type": "accordion",
                "h": 10,
                "content": {
                    "items": [
                        {
                            "title": "Broker",
                            "body": "A central server that receives all messages from publishers and routes them to the correct subscribers. Popular brokers include Eclipse Mosquitto, HiveMQ, and EMQX.",
                        },
                        {
                            "title": "Topics",
                            "body": "Hierarchical UTF-8 strings used to filter messages. Example: `factory/line1/machine3/temperature`. Wildcards: `+` (single level), `#` (multi-level).",
                        },
                        {
                            "title": "QoS Levels",
                            "body": "0 = At most once (fire and forget). 1 = At least once (acknowledged). 2 = Exactly once (four-way handshake).",
                        },
                        {
                            "title": "Retain Flag",
                            "body": "When set, the broker stores the last message on a topic and delivers it immediately to new subscribers.",
                        },
                        {
                            "title": "Last Will & Testament",
                            "body": "A message the broker publishes on the client's behalf if the client disconnects ungracefully.",
                        },
                    ]
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Python with paho-mqtt"},
            },
            {
                "type": "code_block",
                "h": 10,
                "content": {
                    "language": "python",
                    "code": "import paho.mqtt.client as mqtt\n\nBROKER = 'broker.hivemq.com'\nTOPIC  = 'techlearn/demo/temperature'\n\ndef on_connect(client, userdata, flags, rc):\n    print(f'Connected with code {rc}')\n    client.subscribe(TOPIC)\n\ndef on_message(client, userdata, msg):\n    print(f'{msg.topic}: {msg.payload.decode()}')\n\nclient = mqtt.Client()\nclient.on_connect = on_connect\nclient.on_message = on_message\nclient.connect(BROKER, 1883, keepalive=60)\nclient.loop_forever()",
                },
            },
            {
                "type": "code_block",
                "h": 7,
                "content": {
                    "language": "python",
                    "code": "# Publisher\nimport paho.mqtt.client as mqtt, time, random\nclient = mqtt.Client()\nclient.connect('broker.hivemq.com', 1883)\nwhile True:\n    temp = round(20 + random.uniform(-2, 2), 1)\n    client.publish('techlearn/demo/temperature', temp, qos=1)\n    time.sleep(5)",
                },
            },
            {
                "type": "mqtt_chart",
                "h": 8,
                "content": {
                    "broker_alias": "hivemq-public",
                    "topic": "techlearn/demo/temperature",
                    "chart_type": "line",
                    "label": "Temperature °C",
                    "window_seconds": 60,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "QoS Level Comparison"},
            },
            {
                "type": "comparison_table",
                "h": 6,
                "content": {
                    "columns": ["QoS 0", "QoS 1", "QoS 2"],
                    "rows": [
                        [
                            "No acknowledgement",
                            "PUBACK required",
                            "4-message handshake",
                        ],
                        ["Fastest", "Moderate overhead", "Highest overhead"],
                        ["May lose messages", "May duplicate messages", "Exactly once"],
                        ["Sensor telemetry", "Commands", "Financial transactions"],
                    ],
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "Which MQTT wildcard matches exactly one topic level?",
                            "options": ["#", "+", "*", "?"],
                            "answer": 1,
                            "explanation": "+ matches a single level; # matches zero or more levels.",
                        },
                        {
                            "q": "What QoS level guarantees exactly-once delivery?",
                            "options": ["0", "1", "2", "3"],
                            "answer": 2,
                            "explanation": "QoS 2 uses a four-message handshake to ensure exactly-once delivery.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 4: MQTT with ESP32 ──────────────────────────────────────────────
def t4(now, aid):
    return tut(
        title="MQTT with ESP32: Connecting Sensors to the Cloud",
        subtitle="Build a Wi-Fi-connected temperature monitor with real-time MQTT publishing",
        description="Step-by-step guide to connecting an ESP32 microcontroller to an MQTT broker, reading a DHT22 sensor, and checking the readings from your computer.",
        category="IoT",
        tags=["ESP32", "MQTT", "DHT22", "Arduino", "IoT", "Wi-Fi"],
        difficulty="intermediate",
        mins=45,
        layout=[
            # OPENART PROMPT: Realistic photograph-style render of an ESP32 development board connected to a DHT22 temperature sensor on a breadboard, USB cable attached, green PCB, white background, macro photography style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "MQTT with ESP32",
                    "subtitle": "From sensor to cloud in minutes",
                    "image_url": "/images/esp32-mqtt-hero.jpg",
                    "overlay_opacity": 0.45,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Hardware Required"},
            },
            {
                "type": "table",
                "h": 6,
                "content": {
                    "headers": ["Component", "Qty", "Notes"],
                    "rows": [
                        ["ESP32 DevKit v1", "1", "Any 38-pin ESP32 board"],
                        ["DHT22 sensor", "1", "Also sold as AM2302"],
                        ["10 kΩ resistor", "1", "Pull-up for DHT22 data line"],
                        ["Breadboard + jumpers", "1 set", "—"],
                    ],
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Wiring Diagram"}},
            # OPENART PROMPT: Clean technical wiring diagram showing ESP32 pin GPIO4 connected through a 10kΩ pull-up resistor to DHT22 data pin, power and ground connections labeled, Fritzing-style illustration on white background
            {
                "type": "image",
                "h": 6,
                "content": {
                    "url": "/images/esp32-dht22-wiring.png",
                    "alt": "ESP32 DHT22 wiring diagram",
                    "caption": "Connect DHT22 DATA → GPIO4 (with 10 kΩ pull-up to 3.3 V)",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Arduino Sketch"}},
            {
                "type": "code_block",
                "h": 14,
                "content": {
                    "language": "cpp",
                    "code": '#include <WiFi.h>\n#include <PubSubClient.h>\n#include <DHT.h>\n\nconst char* SSID     = "YOUR_WIFI";\nconst char* PASSWORD = "YOUR_PASSWORD";\nconst char* BROKER   = "broker.hivemq.com";\nconst char* TOPIC    = "techlearn/esp32/dht22";\n\n#define DHTPIN  4\n#define DHTTYPE DHT22\nDHT dht(DHTPIN, DHTTYPE);\nWiFiClient espClient;\nPubSubClient mqtt(espClient);\n\nvoid setup() {\n  Serial.begin(115200);\n  dht.begin();\n  WiFi.begin(SSID, PASSWORD);\n  Serial.println("Connecting to Wi-Fi...");\n  while (WiFi.status() != WL_CONNECTED) delay(500);\n  Serial.print("Connected, IP address: ");\n  Serial.println(WiFi.localIP());\n  mqtt.setServer(BROKER, 1883);\n}\n\nvoid loop() {\n  if (!mqtt.connected()) {\n    mqtt.connect("esp32-dht22-client");\n  }\n  float t = dht.readTemperature();\n  float h = dht.readHumidity();\n  if (!isnan(t)) {\n    String payload = "{\\"temp\\":" + String(t,1) + ",\\"hum\\":" + String(h,1) + "}";\n    mqtt.publish(TOPIC, payload.c_str(), true);\n    Serial.println("Published " + payload);\n  }\n  mqtt.loop();\n  delay(5000);\n}',
                },
            },
            {
                "type": "serial_monitor",
                "h": 6,
                "content": {
                    "baud_rate": 115200,
                    "lines": [
                        "Connecting to Wi-Fi...",
                        "Connected, IP address: 192.168.1.42",
                        'Published {"temp":23.4,"hum":51.0}',
                        'Published {"temp":23.5,"hum":50.8}',
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Keeping the last reading"},
            },
            {
                "type": "mqtt_value",
                "h": 3,
                "content": {
                    "broker_alias": "hivemq-public",
                    "topic": "techlearn/esp32/dht22",
                    "json_path": "temp",
                    "label": "Temperature",
                    "unit": "°C",
                },
            },
            {
                "type": "mqtt_gauge",
                "h": 5,
                "content": {
                    "broker_alias": "hivemq-public",
                    "topic": "techlearn/esp32/dht22",
                    "json_path": "hum",
                    "label": "Humidity",
                    "unit": "%",
                    "min": 0,
                    "max": 100,
                },
            },
            {
                "type": "mqtt_chart",
                "h": 8,
                "content": {
                    "broker_alias": "hivemq-public",
                    "topic": "techlearn/esp32/dht22",
                    "json_path": "temp",
                    "chart_type": "line",
                    "label": "Temp °C",
                    "window_seconds": 120,
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "success",
                    "title": "Tip: Retain flag",
                    "body": "Set `retain=true` in `mqtt.publish()` so a subscriber that connects later, such as a dashboard, gets the last reading at once.",
                },
            },
            {
                "type": "procedure",
                "h": 8,
                "content": {
                    "steps": [
                        {
                            "title": "Install libraries",
                            "body": "In Arduino IDE: Sketch → Include Library → Manage Libraries. Install **PubSubClient** and **DHT sensor library by Adafruit**.",
                        },
                        {
                            "title": "Configure credentials",
                            "body": "Replace `YOUR_WIFI` and `YOUR_PASSWORD` with your network details.",
                        },
                        {
                            "title": "Upload & open Serial Monitor",
                            "body": "Upload at 115200 baud. Check that the IP address prints and that a reading is published every 5 s, as in the example output above.",
                        },
                        {
                            "title": "Subscribe and verify",
                            "body": "Run `mosquitto_sub -h broker.hivemq.com -t techlearn/esp32/dht22` on your PC to see JSON payloads.",
                        },
                    ]
                },
            },
            {
                "type": "quiz",
                "h": 6,
                "content": {
                    "questions": [
                        {
                            "q": "Why is a pull-up resistor needed on the DHT22 data line?",
                            "options": [
                                "Limits current",
                                "Keeps line HIGH when idle (open-drain bus)",
                                "Filters noise",
                                "Sets baud rate",
                            ],
                            "answer": 1,
                            "explanation": "DHT22 uses a single-wire open-drain protocol; the pull-up ensures the line is HIGH when no device is driving it.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 5: Binary Search Algorithm ─────────────────────────────────────
def t5(now, aid):
    return tut(
        title="Binary Search: Efficient Searching in Sorted Arrays",
        subtitle="From O(n) to O(log n) — understanding divide and conquer",
        description="A thorough examination of the binary search algorithm including iterative and recursive implementations, complexity analysis, and common pitfalls.",
        category="Computer Algorithms",
        tags=[
            "binary search",
            "algorithms",
            "Big O",
            "divide and conquer",
            "searching",
        ],
        difficulty="beginner",
        mins=20,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Binary Search",
                    "subtitle": "Find any element in O(log n) time",
                    "image_url": "/images/binary-search-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The Problem with Linear Search"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Linear search checks every element one by one — O(n) time. For a sorted array of 1 billion elements, worst case is 1 billion comparisons. Binary search exploits the sorted order to halve the search space each step, reaching any element in at most ⌈log₂ n⌉ comparisons.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "T(n) = O(\\log_2 n)",
                    "caption": "Time complexity of binary search",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Algorithm Walkthrough"},
            },
            # OPENART PROMPT: Step-by-step infographic showing binary search on an array [2,5,8,12,16,23,38,56,72,91], target=23, highlighting mid elements in orange and eliminated halves in grey, clean flat design, white background
            {
                "type": "image",
                "h": 6,
                "content": {
                    "url": "/images/binary-search-steps.png",
                    "alt": "Binary search step-by-step",
                    "caption": "Binary search halves the search space at each step",
                },
            },
            {
                "type": "tabs",
                "h": 14,
                "content": {
                    "tabs": [
                        {
                            "label": "Iterative",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = lo + (hi - lo) // 2  # avoids overflow\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1  # not found\n\n# Example\nnums = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91]\nprint(binary_search(nums, 23))  # → 5",
                            },
                        },
                        {
                            "label": "Recursive",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "def binary_search_rec(arr, target, lo=0, hi=None):\n    if hi is None:\n        hi = len(arr) - 1\n    if lo > hi:\n        return -1\n    mid = lo + (hi - lo) // 2\n    if arr[mid] == target:\n        return mid\n    elif arr[mid] < target:\n        return binary_search_rec(arr, target, mid + 1, hi)\n    else:\n        return binary_search_rec(arr, target, lo, mid - 1)",
                            },
                        },
                        {
                            "label": "Java",
                            "content": {
                                "type": "code_block",
                                "language": "java",
                                "code": "public static int binarySearch(int[] arr, int target) {\n    int lo = 0, hi = arr.length - 1;\n    while (lo <= hi) {\n        int mid = lo + (hi - lo) / 2;\n        if (arr[mid] == target) return mid;\n        if (arr[mid] < target) lo = mid + 1;\n        else hi = mid - 1;\n    }\n    return -1;\n}",
                            },
                        },
                    ]
                },
            },
            {
                "type": "note",
                "h": 3,
                "content": {
                    "body": "Use `mid = lo + (hi - lo) // 2` instead of `(lo + hi) // 2` to avoid integer overflow in languages with fixed-width integers."
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Complexity Analysis"},
            },
            {
                "type": "table",
                "h": 5,
                "content": {
                    "headers": ["Case", "Comparisons", "Example (n=1024)"],
                    "rows": [
                        ["Best", "O(1)", "1 comparison"],
                        ["Average", "O(log n)", "~10 comparisons"],
                        ["Worst", "O(log n)", "10 comparisons"],
                    ],
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "How many comparisons does binary search need for n=2²⁰ (≈1M) elements worst case?",
                            "options": ["10", "20", "100", "1,000,000"],
                            "answer": 1,
                            "explanation": "⌈log₂(1,048,576)⌉ = 20 comparisons.",
                        },
                        {
                            "q": "Binary search requires the input array to be:",
                            "options": [
                                "Unsorted",
                                "Sorted",
                                "Unique elements only",
                                "Integers only",
                            ],
                            "answer": 1,
                            "explanation": "Binary search exploits sorted order to discard half the search space each step.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 6: Quicksort ────────────────────────────────────────────────────
def t6(now, aid):
    return tut(
        title="Quicksort: Partition, Recurse, Conquer",
        subtitle="Partition, recurse, conquer — the in-place sort with an O(n log n) average",
        description="Comprehensive guide to Quicksort including the Lomuto partition scheme, randomised pivot selection and worst-case analysis.",
        category="Computer Algorithms",
        tags=["quicksort", "sorting", "algorithms", "recursion", "Big O"],
        difficulty="intermediate",
        mins=30,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Quicksort",
                    "subtitle": "Average O(n log n), elegant, and practical",
                    "image_url": "/images/quicksort-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "How Quicksort Works"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Quicksort is a divide-and-conquer algorithm proposed by Tony Hoare in 1959. It selects a <em>pivot</em> element and partitions the array so that all elements smaller than the pivot are to its left and all larger elements to its right. It then recursively sorts each partition.</p>"
                },
            },
            {
                "type": "mermaid",
                "h": 8,
                "content": {
                    "code": 'flowchart TD\n  A[Array] --> B{Pick pivot}\n  B --> C["Partition: smaller | pivot | larger"]\n  C --> D[Recurse left]\n  C --> E[Recurse right]\n  D --> F[Sorted]\n  E --> F',
                    "caption": "Quicksort recursive structure",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Implementation"}},
            {
                "type": "code_block",
                "h": 12,
                "content": {
                    "language": "python",
                    "code": "import random\n\ndef quicksort(arr, lo=0, hi=None):\n    if hi is None:\n        hi = len(arr) - 1\n    if lo < hi:\n        p = partition(arr, lo, hi)\n        quicksort(arr, lo, p - 1)\n        quicksort(arr, p + 1, hi)\n\ndef partition(arr, lo, hi):\n    # Randomised pivot to avoid worst-case on sorted input\n    pivot_idx = random.randint(lo, hi)\n    arr[pivot_idx], arr[hi] = arr[hi], arr[pivot_idx]\n    pivot = arr[hi]\n    i = lo - 1\n    for j in range(lo, hi):\n        if arr[j] <= pivot:\n            i += 1\n            arr[i], arr[j] = arr[j], arr[i]\n    arr[i+1], arr[hi] = arr[hi], arr[i+1]\n    return i + 1\n\nnums = [3, 6, 8, 10, 1, 2, 1]\nquicksort(nums)\nprint(nums)  # [1, 1, 2, 3, 6, 8, 10]",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Complexity"}},
            {
                "type": "table",
                "h": 5,
                "content": {
                    "headers": ["Case", "Time", "Space"],
                    "rows": [
                        ["Best", "O(n log n)", "O(log n)"],
                        ["Average", "O(n log n)", "O(log n)"],
                        ["Worst (sorted + bad pivot)", "O(n²)", "O(n)"],
                    ],
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "info",
                    "title": "Randomisation prevents worst case",
                    "body": "Always randomise the pivot selection to reduce the probability of worst-case O(n²) behaviour to negligible levels.",
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "T(n) = 2T\\left(\\frac{n}{2}\\right) + O(n) \\Rightarrow O(n \\log n)",
                    "caption": "Recurrence for Quicksort average case",
                },
            },
            {
                "type": "flashcard_deck",
                "h": 8,
                "content": {
                    "cards": [
                        {
                            "front": "What is the worst-case time complexity of Quicksort?",
                            "back": "O(n²) — occurs when the pivot is always the smallest or largest element (e.g. sorted array with first-element pivot).",
                        },
                        {
                            "front": "What partition scheme does Lomuto use?",
                            "back": "Lomuto scans from left to right using a single pointer `i`, swapping elements ≤ pivot to the left partition.",
                        },
                        {
                            "front": "What is an in-place sorting algorithm?",
                            "back": "One that uses O(1) auxiliary space (not counting the call stack). Quicksort is in-place but uses O(log n) stack space for recursion.",
                        },
                    ]
                },
            },
            {
                "type": "quiz",
                "h": 6,
                "content": {
                    "questions": [
                        {
                            "q": "Why does randomised pivot selection help Quicksort?",
                            "options": [
                                "Makes it stable",
                                "Reduces memory usage",
                                "Makes worst case extremely unlikely",
                                "Speeds up partition",
                            ],
                            "answer": 2,
                            "explanation": "Random pivot selection makes it astronomically unlikely to always pick the worst pivot, bringing expected time to O(n log n).",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 7: IoT Architecture and Protocols ───────────────────────────────
def t7(now, aid):
    return tut(
        title="IoT Architecture: From Edge to Cloud",
        subtitle="Understanding the layers, protocols, and design patterns of modern IoT systems",
        description="Explores the four-layer IoT reference model, common protocols (MQTT, CoAP, HTTP, AMQP), edge computing and security for connected devices.",
        category="IoT",
        tags=["IoT", "architecture", "edge computing", "cloud", "CoAP", "AWS IoT"],
        difficulty="intermediate",
        mins=40,
        layout=[
            # OPENART PROMPT: Futuristic infographic of a four-layer IoT architecture pyramid: Perception layer (sensors/actuators) → Network layer → Processing layer → Application layer, connected by arrows, dark gradient background, teal and purple color scheme, modern flat illustration
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "IoT Architecture",
                    "subtitle": "Perception → Network → Processing → Application",
                    "image_url": "/images/iot-architecture-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The Four-Layer IoT Model"},
            },
            {
                "type": "timeline",
                "h": 10,
                "content": {
                    "items": [
                        {
                            "title": "Perception Layer",
                            "body": "Physical sensors and actuators: temperature, pressure, GPS, cameras, motors, relays.",
                        },
                        {
                            "title": "Network Layer",
                            "body": "Connectivity: Wi-Fi, Bluetooth, Zigbee, LoRaWAN, NB-IoT, LTE-M, Ethernet.",
                        },
                        {
                            "title": "Processing Layer",
                            "body": "Edge gateways, fog nodes, and cloud platforms that aggregate, filter, and analyse data.",
                        },
                        {
                            "title": "Application Layer",
                            "body": "Domain-specific services: smart home dashboards, predictive maintenance, fleet tracking, healthcare monitoring.",
                        },
                    ]
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Protocol Comparison"},
            },
            {
                "type": "comparison_table",
                "h": 8,
                "content": {
                    "columns": ["MQTT", "CoAP", "HTTP/REST", "AMQP"],
                    "rows": [
                        [
                            "Pub-Sub",
                            "Request-Response",
                            "Request-Response",
                            "Pub-Sub + Queuing",
                        ],
                        ["TCP", "UDP", "TCP", "TCP"],
                        [
                            "~2 byte header",
                            "~4 byte header",
                            "Large headers",
                            "Large frames",
                        ],
                        ["QoS 0/1/2", "Confirmable/Non", "—", "Acknowledgements"],
                        [
                            "IoT telemetry",
                            "Constrained devices",
                            "Web APIs",
                            "Enterprise messaging",
                        ],
                    ],
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Edge Computing"}},
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Edge computing processes data near the source rather than sending raw data to the cloud. This reduces latency, lowers bandwidth costs, and allows operation during cloud outages. A Raspberry Pi 4 running <strong>AWS Greengrass</strong> or <strong>Azure IoT Edge</strong> is a common edge node pattern.</p>"
                },
            },
            {
                "type": "mermaid",
                "h": 7,
                "content": {
                    "code": "graph LR\n  S1[Sensor 1] --> GW[Edge Gateway]\n  S2[Sensor 2] --> GW\n  S3[Sensor 3] --> GW\n  GW -->|Filtered data| Cloud[Cloud Platform]\n  GW -->|Local action| A[Actuator]\n  Cloud --> DB[(Time-series DB)]",
                    "caption": "Edge gateway pattern",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Security Considerations"},
            },
            {
                "type": "accordion",
                "h": 10,
                "content": {
                    "items": [
                        {
                            "title": "Device Authentication",
                            "body": "Use X.509 certificates or SAS tokens. Avoid shared secrets across devices — compromise of one device should not affect others.",
                        },
                        {
                            "title": "Transport Encryption",
                            "body": "Always use TLS 1.2+ for MQTT (port 8883), CoAP-DTLS, or HTTPS. Never transmit sensor data in plaintext over the internet.",
                        },
                        {
                            "title": "Firmware Updates (OTA)",
                            "body": "Sign firmware images with a private key. Verify the signature on-device before flashing. A compromised OTA mechanism is a critical supply-chain risk.",
                        },
                        {
                            "title": "Network Segmentation",
                            "body": "Place IoT devices on a dedicated VLAN, isolated from corporate IT infrastructure. Use a firewall to restrict outbound destinations.",
                        },
                    ]
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "Which IoT protocol uses UDP and is designed for constrained devices?",
                            "options": ["MQTT", "HTTP", "CoAP", "AMQP"],
                            "answer": 2,
                            "explanation": "CoAP (Constrained Application Protocol) is designed for microcontrollers and uses UDP for low overhead.",
                        },
                        {
                            "q": "What is the primary benefit of edge computing in IoT?",
                            "options": [
                                "Lower device cost",
                                "Reduced latency and bandwidth",
                                "Higher QoS levels",
                                "Longer battery life",
                            ],
                            "answer": 1,
                            "explanation": "Processing data at the edge reduces the round-trip to the cloud, lowers bandwidth usage, and enables local responses.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 8: Dijkstra's Algorithm ────────────────────────────────────────
def t8(now, aid):
    return tut(
        title="Dijkstra's Algorithm: Finding the Shortest Path",
        subtitle="Graph traversal, priority queues, and real-world routing applications",
        description="Complete guide to Dijkstra's shortest-path algorithm with Python implementation using heapq, complexity analysis, and applications in GPS routing and network protocols.",
        category="Computer Algorithms",
        tags=["Dijkstra", "graph", "shortest path", "priority queue", "algorithms"],
        difficulty="intermediate",
        mins=35,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Dijkstra's Algorithm",
                    "subtitle": "Shortest paths in weighted graphs",
                    "image_url": "/images/dijkstra-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The Shortest-Path Problem"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Given a weighted directed graph, find the minimum-cost path from a source vertex to all other vertices. Edsger Dijkstra published his algorithm in 1959; it underpins link-state routing protocols such as OSPF, and many route planners build on it. The algorithm requires <strong>non-negative edge weights</strong>.</p>"
                },
            },
            # OPENART PROMPT: Clean mathematical graph diagram with 6 labeled nodes (A-F) connected by weighted edges with numerical labels, highlighting the shortest path from A to F in bright orange, other paths in grey, white background, educational style
            {
                "type": "image",
                "h": 6,
                "content": {
                    "url": "/images/dijkstra-graph.png",
                    "alt": "Weighted graph for Dijkstra example",
                    "caption": "Find the shortest path from A to all other vertices",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Python Implementation"},
            },
            {
                "type": "code_block",
                "h": 14,
                "content": {
                    "language": "python",
                    "code": "import heapq\nfrom collections import defaultdict\n\ndef dijkstra(graph, start):\n    \"\"\"\n    graph: {node: [(neighbour, weight), ...]}\n    Returns dist dict with shortest distances from start.\n    \"\"\"\n    dist = defaultdict(lambda: float('inf'))\n    dist[start] = 0\n    pq = [(0, start)]   # (cost, node)\n    visited = set()\n\n    while pq:\n        cost, u = heapq.heappop(pq)\n        if u in visited:\n            continue\n        visited.add(u)\n        for v, w in graph[u]:\n            if cost + w < dist[v]:\n                dist[v] = cost + w\n                heapq.heappush(pq, (dist[v], v))\n    return dict(dist)\n\n# Example graph\nG = {\n    'A': [('B', 4), ('C', 2)],\n    'B': [('D', 3), ('C', 1)],\n    'C': [('B', 1), ('D', 5)],\n    'D': [],\n}\nprint(dijkstra(G, 'A'))  # A:0, B:3, C:2, D:6",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Algorithm Trace"}},
            {
                "type": "table",
                "h": 8,
                "content": {
                    "headers": [
                        "Step",
                        "Pop",
                        "dist[A]",
                        "dist[B]",
                        "dist[C]",
                        "dist[D]",
                    ],
                    "rows": [
                        ["Init", "—", "0", "∞", "∞", "∞"],
                        ["1", "A (0)", "0", "4", "2", "∞"],
                        ["2", "C (2)", "0", "3", "2", "7"],
                        ["3", "B (3)", "0", "3", "2", "6"],
                        ["4", "D (6)", "0", "3", "2", "6"],
                    ],
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "T = O((V + E) \\log V)",
                    "caption": "Complexity with a binary min-heap priority queue",
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "warning",
                    "title": "Negative weights",
                    "body": "Dijkstra's algorithm is incorrect when negative-weight edges exist. Use **Bellman-Ford** (O(VE)) for graphs with negative weights.",
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "What data structure gives Dijkstra its O((V+E) log V) complexity?",
                            "options": [
                                "Stack",
                                "Queue",
                                "Min-heap (priority queue)",
                                "Hash table",
                            ],
                            "answer": 2,
                            "explanation": "A min-heap allows O(log V) extraction of the minimum-distance unvisited vertex.",
                        },
                        {
                            "q": "Dijkstra's algorithm fails when edges have:",
                            "options": [
                                "Large weights",
                                "Negative weights",
                                "Floating-point weights",
                                "More than 2 endpoints",
                            ],
                            "answer": 1,
                            "explanation": "Negative weights can cause the greedy relaxation to produce incorrect results.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 9: LED and Resistor Basics ─────────────────────────────────────
def t9(now, aid):
    return tut(
        title="LEDs and Current-Limiting Resistors",
        subtitle="How to safely drive LEDs without burning them out",
        description="Practical guide to LED forward voltage, forward current, and calculating the correct current-limiting resistor for single and multi-LED circuits.",
        category="Electronics Basics",
        tags=["LED", "resistor", "forward voltage", "current limiting", "circuits"],
        difficulty="beginner",
        mins=20,
        layout=[
            # OPENART PROMPT: Photorealistic 3D render of a red LED and a resistor on a white background with subtle circuit board texture, soft studio lighting, product photography style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "LEDs & Current-Limiting Resistors",
                    "subtitle": "Protect your LEDs every time",
                    "image_url": "/images/led-resistor-hero.jpg",
                    "overlay_opacity": 0.4,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "LED Fundamentals"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>A Light-Emitting Diode (LED) is a semiconductor device that emits light when current flows through it in the forward direction. Unlike a resistor, an LED has a <strong>forward voltage drop</strong> (V<sub>F</sub>) and must be current-limited to avoid destruction.</p>"
                },
            },
            {
                "type": "table",
                "h": 6,
                "content": {
                    "headers": ["LED Colour", "Typical Vf", "Typical If"],
                    "rows": [
                        ["Red", "1.8 – 2.2 V", "10 – 20 mA"],
                        ["Green", "2.0 – 3.5 V", "10 – 20 mA"],
                        ["Blue", "3.0 – 3.5 V", "10 – 20 mA"],
                        ["White", "3.0 – 3.5 V", "10 – 20 mA"],
                        ["Infrared", "1.2 – 1.6 V", "20 – 50 mA"],
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Calculating the Resistor"},
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "R = \\frac{V_{supply} - V_F}{I_F}",
                    "caption": "Current-limiting resistor formula",
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "info",
                    "title": "Example",
                    "body": "5 V supply, red LED (Vf=2.0 V), target If=15 mA:\nR = (5 − 2.0) / 0.015 = **200 Ω** → use nearest standard value **220 Ω**",
                },
            },
            {
                "type": "sim_electronics",
                "h": 10,
                "content": {
                    "circuit": "led_resistor",
                    "controls": ["supply_voltage", "led_color", "resistor_value"],
                    "show_brightness": True,
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Multiple LEDs"}},
            {
                "type": "tabs",
                "h": 8,
                "content": {
                    "tabs": [
                        {
                            "label": "Series",
                            "content": {
                                "type": "paragraph",
                                "html": "<p>In series, the same current flows through all LEDs. Total forward voltage is the sum of individual Vf values.<br><strong>R = (Vsupply − ΣVf) / If</strong></p>",
                            },
                        },
                        {
                            "label": "Parallel",
                            "content": {
                                "type": "paragraph",
                                "html": "<p>Parallel LEDs share the supply voltage but split the current. Each branch should have its own resistor because Vf variations cause unequal current sharing.</p>",
                            },
                        },
                    ]
                },
            },
            {
                "type": "note",
                "h": 3,
                "content": {
                    "body": "Always pick the next higher standard resistor value (E12 or E24 series) to stay within the LED's maximum current rating."
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "You have a 9 V supply and a blue LED (Vf=3.2 V, If=20 mA). What resistor do you need?",
                            "options": ["160 Ω", "290 Ω", "450 Ω", "200 Ω"],
                            "answer": 1,
                            "explanation": "R = (9 − 3.2) / 0.02 = 5.8 / 0.02 = 290 Ω. Nearest standard (E12) is 330 Ω.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 10: MQTT QoS Deep Dive ─────────────────────────────────────────
def t10(now, aid):
    return tut(
        title="MQTT QoS Levels: At-Most-Once, At-Least-Once, Exactly-Once",
        subtitle="When to use each QoS level and the tradeoffs involved",
        description="In-depth exploration of MQTT QoS 0, 1, and 2 message delivery semantics, packet flows, session persistence, and practical recommendations for IoT applications.",
        category="MQTT",
        tags=["MQTT", "QoS", "reliability", "IoT", "messaging"],
        difficulty="intermediate",
        mins=25,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "MQTT QoS Deep Dive",
                    "subtitle": "Choosing the right delivery guarantee",
                    "image_url": "/images/mqtt-qos-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "QoS 0 — At Most Once"},
            },
            {
                "type": "mermaid",
                "h": 5,
                "content": {
                    "code": "sequenceDiagram\n  Publisher->>Broker: PUBLISH (QoS 0)\n  Broker-->>Subscriber: PUBLISH (QoS 0)",
                    "caption": "QoS 0: fire and forget, no acknowledgement",
                },
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>QoS 0 is the simplest and most efficient level. The message is sent once with no retry. Suitable for high-frequency telemetry where occasional loss is acceptable, such as continuous sensor readings.</p>"
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "QoS 1 — At Least Once"},
            },
            {
                "type": "mermaid",
                "h": 6,
                "content": {
                    "code": "sequenceDiagram\n  Publisher->>Broker: PUBLISH (QoS 1, packetId=1)\n  Broker-->>Publisher: PUBACK (packetId=1)\n  Broker->>Subscriber: PUBLISH (QoS 1)\n  Subscriber-->>Broker: PUBACK",
                    "caption": "QoS 1: acknowledged delivery, duplicates possible",
                },
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>QoS 1 ensures the message is delivered <em>at least</em> once. If no PUBACK is received within the timeout, the publisher retransmits with the DUP flag set. Subscribers may receive duplicates and should be idempotent.</p>"
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "QoS 2 — Exactly Once"},
            },
            {
                "type": "mermaid",
                "h": 7,
                "content": {
                    "code": "sequenceDiagram\n  Publisher->>Broker: PUBLISH (QoS 2, pid=1)\n  Broker-->>Publisher: PUBREC (pid=1)\n  Publisher->>Broker: PUBREL (pid=1)\n  Broker-->>Publisher: PUBCOMP (pid=1)",
                    "caption": "QoS 2: four-message handshake guarantees exactly-once",
                },
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>QoS 2 uses a four-step handshake: PUBLISH → PUBREC → PUBREL → PUBCOMP. The broker stores the message until PUBCOMP, ensuring it is delivered exactly once. This is the most reliable but highest-overhead level.</p>"
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Choosing the Right QoS"},
            },
            {
                "type": "table",
                "h": 7,
                "content": {
                    "headers": ["Use Case", "Recommended QoS", "Reason"],
                    "rows": [
                        [
                            "Continuous temperature readings",
                            "0",
                            "Loss of one sample is acceptable",
                        ],
                        [
                            "Device command (on/off)",
                            "1",
                            "Must arrive, idempotent commands tolerate duplicates",
                        ],
                        [
                            "Financial transaction trigger",
                            "2",
                            "Exactly once, no duplicates acceptable",
                        ],
                        [
                            "Firmware OTA chunk",
                            "1 or 2",
                            "Integrity critical; use checksums with QoS 1",
                        ],
                        [
                            "Heartbeat / keep-alive",
                            "0",
                            "High frequency, loss unimportant",
                        ],
                    ],
                },
            },
            {
                "type": "sensor_feed",
                "h": 6,
                "content": {
                    "broker_alias": "hivemq-public",
                    "topic": "techlearn/qos-demo/sensor",
                    "label": "Live QoS demo sensor",
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "How many MQTT packets are exchanged for a single QoS 2 publish?",
                            "options": ["1", "2", "3", "4"],
                            "answer": 3,
                            "explanation": "PUBLISH + PUBREC + PUBREL + PUBCOMP = 4 packets.",
                        },
                        {
                            "q": "Which QoS level can result in duplicate message delivery?",
                            "options": [
                                "QoS 0 only",
                                "QoS 1 only",
                                "QoS 2 only",
                                "QoS 0 and 1",
                            ],
                            "answer": 1,
                            "explanation": "QoS 1 retransmits on timeout and the subscriber may receive the same message more than once.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 11: Fourier Transform ───────────────────────────────────────────
def t11(now, aid):
    return tut(
        title="The Fourier Transform: From Time Domain to Frequency Domain",
        subtitle="Understanding signal decomposition with FFT and applications in audio, RF, and IoT",
        description="Rigorous introduction to the Discrete Fourier Transform and Fast Fourier Transform (FFT) with NumPy examples, spectral analysis, and applications in IoT sensor signal processing.",
        category="Computer Algorithms",
        tags=[
            "Fourier transform",
            "FFT",
            "signal processing",
            "NumPy",
            "frequency domain",
        ],
        difficulty="advanced",
        mins=45,
        layout=[
            # OPENART PROMPT: Split-screen scientific illustration: left side shows a complex time-domain waveform, right side shows its frequency spectrum as vertical bars, connected by an FFT arrow in the center, dark background with neon blue and green, academic poster style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "The Fourier Transform",
                    "subtitle": "Every signal is a sum of sinusoids",
                    "image_url": "/images/fourier-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The Continuous Fourier Transform"},
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "\\hat{f}(\\xi) = \\int_{-\\infty}^{\\infty} f(t)\\, e^{-2\\pi i \\xi t}\\, dt",
                    "caption": "Continuous Fourier Transform",
                },
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>The Fourier Transform decomposes a function of time into its constituent frequencies. The inverse transform reconstructs the original signal. For discrete, sampled signals (all digital data), we use the <strong>Discrete Fourier Transform (DFT)</strong>.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "X[k] = \\sum_{n=0}^{N-1} x[n]\\, e^{-j2\\pi kn/N}, \\quad k=0,\\ldots,N-1",
                    "caption": "Discrete Fourier Transform (DFT)",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Fast Fourier Transform (FFT)"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>The FFT (Cooley-Tukey, 1965) computes the DFT in O(N log N) instead of O(N²) by exploiting the symmetry of the complex exponentials. For N=1024, this is about 100 times fewer operations.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "T_{DFT} = O(N^2) \\qquad T_{FFT} = O(N \\log N)",
                    "caption": "Complexity comparison",
                },
            },
            {
                "type": "code_block",
                "h": 12,
                "content": {
                    "language": "python",
                    "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\n# Synthetic signal: 50 Hz + 120 Hz + noise\nFs = 1000          # sampling frequency (Hz)\nT  = 1/Fs\nN  = 1000          # number of samples\nt  = np.linspace(0, N*T, N, endpoint=False)\nx  = np.sin(2*np.pi*50*t) + 0.5*np.sin(2*np.pi*120*t) + 0.2*np.random.randn(N)\n\n# FFT\nX  = np.fft.rfft(x)\nfreqs = np.fft.rfftfreq(N, T)\nmag   = np.abs(X) / N\n\nplt.figure(figsize=(10,4))\nplt.plot(freqs, mag)\nplt.xlabel('Frequency (Hz)')\nplt.ylabel('Magnitude')\nplt.title('Frequency Spectrum')\nplt.grid(True)\nplt.show()",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Applications in IoT"},
            },
            {
                "type": "accordion",
                "h": 8,
                "content": {
                    "items": [
                        {
                            "title": "Vibration Monitoring",
                            "body": "Accelerometers on motors output time-domain vibration signals. FFT reveals dominant frequencies corresponding to bearing defects, imbalance, or misalignment.",
                        },
                        {
                            "title": "Audio Processing",
                            "body": "Microphones capture pressure waves. FFT enables spectrum analysis for speech recognition, acoustic event detection, and noise classification.",
                        },
                        {
                            "title": "Power Quality Analysis",
                            "body": "Current sensors capture waveforms from industrial equipment. FFT detects harmonic distortion indicating faulty drives or non-linear loads.",
                        },
                        {
                            "title": "Wireless Interference",
                            "body": "RF spectrum analysers use FFT to visualise 2.4 GHz Wi-Fi/Bluetooth channel occupancy and identify interfering signals.",
                        },
                    ]
                },
            },
            {
                "type": "sim_signal",
                "h": 8,
                "content": {
                    "mode": "fft",
                    "default_frequencies": [50, 120],
                    "controls": ["add_frequency", "add_noise", "sample_rate"],
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "What is the FFT time complexity for N samples?",
                            "options": ["O(N)", "O(N log N)", "O(N²)", "O(log N)"],
                            "answer": 1,
                            "explanation": "The Cooley-Tukey FFT algorithm runs in O(N log N) time.",
                        },
                        {
                            "q": "The Nyquist theorem states that to faithfully capture a frequency f, the sampling rate must be:",
                            "options": ["≥ f", "≥ 2f", "≥ f/2", "≥ 4f"],
                            "answer": 1,
                            "explanation": "The sampling rate must be at least twice the highest frequency present (Nyquist rate = 2f).",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 12: LoRaWAN for IoT ─────────────────────────────────────────────
def t12(now, aid):
    return tut(
        title="LoRaWAN: Long-Range IoT Connectivity",
        subtitle="Low-power wide-area networking for remote sensor deployments",
        description="Introduction to LoRa modulation, LoRaWAN network architecture, device classes, spreading factors, and an Arduino sensor node using the LMIC library.",
        category="IoT",
        tags=["LoRaWAN", "LoRa", "LPWAN", "TTN", "IoT", "long range"],
        difficulty="intermediate",
        mins=40,
        layout=[
            # OPENART PROMPT: Panoramic illustration of a rural landscape with a LoRa gateway on a hilltop antenna tower, radio waves emanating and reaching small sensor nodes in fields and buildings up to 10km away, sunset sky, technical-artistic style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "LoRaWAN",
                    "subtitle": "10 km range, years of battery life",
                    "image_url": "/images/lorawan-hero.jpg",
                    "overlay_opacity": 0.45,
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "LoRa vs LoRaWAN"}},
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p><strong>LoRa</strong> (Long Range) is a proprietary chirp-spread-spectrum (CSS) physical-layer modulation developed by Semtech. <strong>LoRaWAN</strong> is the open MAC and network protocol built on top of LoRa, standardised by the LoRa Alliance. LoRaWAN defines end-devices, gateways, a network server, and an application server.</p>"
                },
            },
            {
                "type": "mermaid",
                "h": 7,
                "content": {
                    "code": "graph LR\n  ED[End Device] -->|LoRa RF| GW[Gateway]\n  GW -->|IP/UDP| NS[Network Server]\n  NS -->|HTTPS/MQTT| AS[Application Server]\n  AS --> DB[(Database)]",
                    "caption": "LoRaWAN network architecture",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Spreading Factors"},
            },
            {
                "type": "table",
                "h": 7,
                "content": {
                    "headers": ["SF", "Bit Rate", "Range", "Air Time (12B)"],
                    "rows": [
                        ["SF7", "5.47 kbps", "~2 km", "~51 ms"],
                        ["SF9", "1.76 kbps", "~5 km", "~185 ms"],
                        ["SF12", "0.25 kbps", "~15 km", "~1482 ms"],
                    ],
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "info",
                    "title": "ADR",
                    "body": "Adaptive Data Rate (ADR) allows the network server to automatically select the best SF and TX power to optimise battery life and network capacity.",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Device Classes"}},
            {
                "type": "comparison_table",
                "h": 6,
                "content": {
                    "columns": ["Class A", "Class B", "Class C"],
                    "rows": [
                        [
                            "Uplink any time",
                            "Scheduled receive slots",
                            "Always listening",
                        ],
                        [
                            "2 short downlink windows",
                            "Beacon-synchronised",
                            "Continuous RX",
                        ],
                        ["Lowest power", "Medium power", "Highest power"],
                        ["Sensors, actuators", "Smart meters", "Mains-powered devices"],
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Arduino sketch: LoRaWAN with LMIC"},
            },
            {
                "type": "code_block",
                "h": 10,
                "content": {
                    "language": "cpp",
                    "code": '#include <lmic.h>\n#include <hal/hal.h>\n\n// TTN Device EUI, App EUI, App Key (MSB for EUIs, MSB for Key)\nstatic const u1_t PROGMEM DEVEUI[8] = { 0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x01 };\nstatic const u1_t PROGMEM APPEUI[8] = { 0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00 };\nstatic const u1_t PROGMEM APPKEY[16] = { 0x2B,0x7E,0x15,0x16,/* ... */ };\n\nvoid onEvent(ev_t ev) {\n  if (ev == EV_JOINED) Serial.println("Joined TTN!");\n  if (ev == EV_TXCOMPLETE) Serial.println("TX complete");\n}\n\nvoid setup() { LMIC_init(); LMIC_startJoining(); }\nvoid loop()  { os_runloop_once(); }',
                },
            },
            {
                "type": "quiz",
                "h": 6,
                "content": {
                    "questions": [
                        {
                            "q": "Which spreading factor gives the longest range but lowest data rate?",
                            "options": ["SF7", "SF9", "SF12", "SF1"],
                            "answer": 2,
                            "explanation": "Higher spreading factors increase processing gain and range but reduce data rate and increase air time.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 13: PID Controllers ─────────────────────────────────────────────
def t13(now, aid):
    return tut(
        title="PID Controllers: Feedback Control for Embedded Systems",
        subtitle="Proportional-Integral-Derivative control theory and C implementation",
        description="From the PID control law to a bare-metal C implementation for microcontrollers, including tuning methods (Ziegler-Nichols), anti-windup, and real-world examples.",
        category="IoT",
        tags=["PID", "control theory", "embedded", "C", "feedback", "automation"],
        difficulty="advanced",
        mins=50,
        layout=[
            # OPENART PROMPT: Technical diagram of a closed-loop PID control system showing setpoint, summing junction, PID controller block, plant/process block, sensor feedback path, with labeled signals (error, output, measurement), clean engineering schematic style on white background
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "PID Controllers",
                    "subtitle": "The backbone of industrial and embedded control",
                    "image_url": "/images/pid-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The PID Control Law"},
            },
            {
                "type": "math_equation",
                "h": 4,
                "content": {
                    "latex": "u(t) = K_p e(t) + K_i \\int_0^t e(\\tau)\\,d\\tau + K_d \\frac{de(t)}{dt}",
                    "caption": "Continuous-time PID control law",
                },
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p><strong>P</strong> (Proportional): corrects in proportion to the current error. Too high → oscillation.<br><strong>I</strong> (Integral): eliminates steady-state error by accumulating past errors.<br><strong>D</strong> (Derivative): anticipates future error by reacting to the rate of change. Sensitive to noise.</p>"
                },
            },
            {
                "type": "mermaid",
                "h": 6,
                "content": {
                    "code": "graph LR\n  SP[Setpoint] --> S((+/-))\n  S --> P[Proportional Kp]\n  S --> I[Integral Ki]\n  S --> D[Derivative Kd]\n  P --> SUM((Σ))\n  I --> SUM\n  D --> SUM\n  SUM --> Plant\n  Plant --> Sensor\n  Sensor -->|feedback| S",
                    "caption": "PID closed-loop block diagram",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Discrete Implementation in C"},
            },
            {
                "type": "code_block",
                "h": 14,
                "content": {
                    "language": "c",
                    "code": "typedef struct {\n    float Kp, Ki, Kd;\n    float setpoint;\n    float integral;\n    float prev_error;\n    float output_min, output_max;\n} PID;\n\nfloat pid_update(PID *pid, float measurement, float dt) {\n    float error = pid->setpoint - measurement;\n\n    // Proportional\n    float P = pid->Kp * error;\n\n    // Integral with anti-windup clamp\n    pid->integral += error * dt;\n    float I = pid->Ki * pid->integral;\n\n    // Derivative (on measurement to avoid derivative kick)\n    float D = -pid->Kd * (measurement - pid->prev_error) / dt;\n    pid->prev_error = measurement;\n\n    float output = P + I + D;\n    // Clamp output\n    if (output > pid->output_max) output = pid->output_max;\n    if (output < pid->output_min) output = pid->output_min;\n    return output;\n}",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Ziegler-Nichols Tuning"},
            },
            {
                "type": "table",
                "h": 6,
                "content": {
                    "headers": ["Controller", "Kp", "Ki", "Kd"],
                    "rows": [
                        ["P", "0.50 Ku", "—", "—"],
                        ["PI", "0.45 Ku", "0.54 Ku/Tu", "—"],
                        ["PID", "0.60 Ku", "1.20 Ku/Tu", "0.075 Ku·Tu"],
                    ],
                },
            },
            {
                "type": "note",
                "h": 3,
                "content": {
                    "body": "Ku = ultimate gain (at which sustained oscillations occur). Tu = oscillation period. ZN tuning gives a good starting point but usually requires fine-tuning."
                },
            },
            {
                "type": "sim_control",
                "h": 10,
                "content": {
                    "mode": "pid_tuner",
                    "plant": "first_order",
                    "controls": ["Kp", "Ki", "Kd", "setpoint"],
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "Which PID term eliminates steady-state error?",
                            "options": ["P", "I", "D", "All three"],
                            "answer": 1,
                            "explanation": "The Integral term accumulates error over time and drives the steady-state error to zero.",
                        },
                        {
                            "q": "Why is the derivative term computed on measurement rather than error?",
                            "options": [
                                "Faster computation",
                                "Avoids derivative kick on setpoint changes",
                                "Reduces noise",
                                "Improves stability",
                            ],
                            "answer": 1,
                            "explanation": "A sudden setpoint change causes a spike in error, which creates a large unwanted derivative kick. Computing D on measurement avoids this.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 14: Boolean Logic and Logic Gates ────────────────────────────────
def t14(now, aid):
    return tut(
        title="Boolean Logic and Logic Gates: The Foundation of Digital Circuits",
        subtitle="From truth tables to NAND gates — understanding digital electronics",
        description="Comprehensive introduction to Boolean algebra, fundamental logic gates (AND, OR, NOT, NAND, NOR, XOR), truth tables, and how to build any circuit from NAND gates alone.",
        category="Electronics Basics",
        tags=[
            "logic gates",
            "Boolean algebra",
            "digital circuits",
            "NAND",
            "truth table",
        ],
        difficulty="beginner",
        mins=30,
        layout=[
            # OPENART PROMPT: Colorful flat infographic showing the 7 basic logic gates (AND, OR, NOT, NAND, NOR, XOR, XNOR) with their standard symbols, truth table summaries, and output descriptions, white background, clean modern educational style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Boolean Logic & Logic Gates",
                    "subtitle": "The alphabet of digital systems",
                    "image_url": "/images/logic-gates-hero.jpg",
                    "overlay_opacity": 0.45,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Boolean Algebra Fundamentals"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>Boolean algebra, developed by George Boole in 1847, uses two values: TRUE (1) and FALSE (0). Three fundamental operations — AND (·), OR (+), NOT (¬) — are sufficient to express any logical function.</p>"
                },
            },
            {
                "type": "table",
                "h": 8,
                "content": {
                    "headers": ["Gate", "Symbol", "Boolean", "Output is 1 when…"],
                    "rows": [
                        ["AND", "·", "A · B", "Both inputs are 1"],
                        ["OR", "+", "A + B", "At least one input is 1"],
                        ["NOT", "¬", "¬A", "Input is 0"],
                        ["NAND", "·¬", "¬(A · B)", "NOT both inputs are 1"],
                        ["NOR", "+¬", "¬(A + B)", "Neither input is 1"],
                        ["XOR", "⊕", "A ⊕ B", "Inputs are different"],
                        ["XNOR", "⊙", "¬(A ⊕ B)", "Inputs are the same"],
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "NAND Gate: Functionally Complete"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>The NAND gate is <strong>functionally complete</strong>: any Boolean function can be implemented using only NAND gates. That makes NAND a basic building block of digital chips.</p>"
                },
            },
            {
                "type": "image_hotspot",
                "h": 8,
                "content": {
                    "url": "/images/nand-universality.png",
                    "alt": "NAND gate universality diagram",
                    "hotspots": [
                        {
                            "x": 20,
                            "y": 30,
                            "label": "NOT from NAND",
                            "body": "Tie both NAND inputs together: output = ¬A",
                        },
                        {
                            "x": 55,
                            "y": 50,
                            "label": "AND from NAND",
                            "body": "Two NANDs: first computes ¬(A·B), second inverts to get A·B",
                        },
                        {
                            "x": 80,
                            "y": 70,
                            "label": "OR from NAND",
                            "body": "Three NANDs using De Morgan's theorem: A+B = ¬(¬A · ¬B)",
                        },
                    ],
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "De Morgan's Theorems"},
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "\\overline{A \\cdot B} = \\bar{A} + \\bar{B} \\qquad \\overline{A + B} = \\bar{A} \\cdot \\bar{B}",
                    "caption": "De Morgan's theorems — essential for gate minimisation",
                },
            },
            {
                "type": "sim_electronics",
                "h": 10,
                "content": {
                    "circuit": "logic_gates_interactive",
                    "controls": ["gate_type", "input_a", "input_b"],
                    "show_truth_table": True,
                },
            },
            {
                "type": "quiz",
                "h": 8,
                "content": {
                    "questions": [
                        {
                            "q": "What is the output of NAND(1, 1)?",
                            "options": ["0", "1", "Undefined", "2"],
                            "answer": 0,
                            "explanation": "NAND(1,1) = NOT(1·1) = NOT(1) = 0.",
                        },
                        {
                            "q": "According to De Morgan's theorem, ¬(A + B) equals:",
                            "options": ["¬A + ¬B", "¬A · ¬B", "A · B", "¬A · B"],
                            "answer": 1,
                            "explanation": "De Morgan: NOT(A OR B) = NOT-A AND NOT-B.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 15: FreeRTOS for Microcontrollers ───────────────────────────────
def t15(now, aid):
    return tut(
        title="FreeRTOS: Real-Time Operating System for Microcontrollers",
        subtitle="Tasks, queues, semaphores, and timers on ESP32 and STM32",
        description="Practical guide to FreeRTOS concepts: task creation and priorities, inter-task communication with queues, synchronisation with semaphores, and software timers — all demonstrated on ESP32.",
        category="IoT",
        tags=["FreeRTOS", "RTOS", "ESP32", "embedded", "multitasking", "C"],
        difficulty="advanced",
        mins=55,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "FreeRTOS",
                    "subtitle": "Deterministic multitasking on microcontrollers",
                    "image_url": "/images/freertos-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Why an RTOS?"}},
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>A bare-metal superloop (loop() in Arduino) blocks on slow operations and can miss time-critical events. An RTOS provides <strong>preemptive multitasking</strong>: the kernel switches between tasks at fixed intervals (tick rate), ensuring that high-priority tasks always run within a bounded deadline — the definition of <em>real-time</em>.</p>"
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Task Creation"}},
            {
                "type": "code_block",
                "h": 10,
                "content": {
                    "language": "c",
                    "code": '#include "freertos/FreeRTOS.h"\n#include "freertos/task.h"\n\nvoid sensor_task(void *pvParameters) {\n    for (;;) {\n        float temp = read_sensor();          // blocking read\n        xQueueSend(tempQueue, &temp, 0);\n        vTaskDelay(pdMS_TO_TICKS(500));      // yield for 500 ms\n    }\n}\n\nvoid mqtt_task(void *pvParameters) {\n    float temp;\n    for (;;) {\n        if (xQueueReceive(tempQueue, &temp, portMAX_DELAY)) {\n            mqtt_publish("sensors/temp", temp);\n        }\n    }\n}\n\nvoid app_main(void) {\n    tempQueue = xQueueCreate(10, sizeof(float));\n    xTaskCreate(sensor_task, "sensor", 2048, NULL, 2, NULL);\n    xTaskCreate(mqtt_task,   "mqtt",   4096, NULL, 1, NULL);\n}',
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "FreeRTOS Primitives"},
            },
            {
                "type": "accordion",
                "h": 12,
                "content": {
                    "items": [
                        {
                            "title": "Tasks",
                            "body": "Independent units of execution with their own stack. Priority 0 = idle, higher number = higher priority. The scheduler always runs the highest-priority ready task.",
                        },
                        {
                            "title": "Queues",
                            "body": "Thread-safe FIFO buffers for passing data between tasks. `xQueueSend` blocks if full; `xQueueReceive` blocks if empty (with configurable timeout).",
                        },
                        {
                            "title": "Semaphores",
                            "body": "Binary semaphore for signalling events; counting semaphore for resource counting; mutex (mutually exclusive) for protecting shared resources.",
                        },
                        {
                            "title": "Software Timers",
                            "body": "Execute a callback from the timer task at a specified period. `xTimerCreate`, `xTimerStart`. Not for hard real-time — use hardware timers for precise timing.",
                        },
                        {
                            "title": "Event Groups",
                            "body": "24-bit flags that tasks can set and wait on. Multiple tasks can be unblocked simultaneously when a combination of bits is set.",
                        },
                    ]
                },
            },
            {
                "type": "table",
                "h": 6,
                "content": {
                    "headers": ["Primitive", "Use Case", "API"],
                    "rows": [
                        [
                            "Queue",
                            "Producer → consumer data",
                            "xQueueCreate / Send / Receive",
                        ],
                        [
                            "Binary Semaphore",
                            "ISR to task signalling",
                            "xSemaphoreGive / Take",
                        ],
                        ["Mutex", "Shared resource (I2C bus)", "xSemaphoreCreateMutex"],
                        [
                            "Software Timer",
                            "Periodic callbacks",
                            "xTimerCreate / Start",
                        ],
                    ],
                },
            },
            {
                "type": "note",
                "h": 3,
                "content": {
                    "body": "On ESP32, FreeRTOS is pre-integrated in ESP-IDF. `app_main()` runs as a FreeRTOS task. Call `vTaskDelete(NULL)` if app_main should exit."
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "What happens when a higher-priority task becomes ready in a preemptive RTOS?",
                            "options": [
                                "It waits for the current task to finish",
                                "The current task is preempted immediately",
                                "It is added to a queue",
                                "The tick rate increases",
                            ],
                            "answer": 1,
                            "explanation": "The scheduler preempts the running task and switches to the higher-priority ready task immediately.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 16: Graph Representations & BFS/DFS ────────────────────────────
def t16(now, aid):
    return tut(
        title="Graph Representations, BFS, and DFS",
        subtitle="Adjacency lists, matrices, and the two fundamental graph traversal algorithms",
        description="Covers adjacency list and matrix representations, Breadth-First Search (BFS) for shortest unweighted paths, Depth-First Search (DFS) for topological sort and cycle detection, with Python implementations.",
        category="Computer Algorithms",
        tags=["graphs", "BFS", "DFS", "adjacency list", "algorithms", "Python"],
        difficulty="intermediate",
        mins=35,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Graph Traversal: BFS & DFS",
                    "subtitle": "Navigate any network structure",
                    "image_url": "/images/graph-traversal-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Graph Representations"},
            },
            {
                "type": "tabs",
                "h": 10,
                "content": {
                    "tabs": [
                        {
                            "label": "Adjacency List",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "from collections import defaultdict\n\nG = defaultdict(list)\nG['A'] += ['B', 'C']\nG['B'] += ['D']\nG['C'] += ['D', 'E']\n# O(V + E) space — preferred for sparse graphs",
                            },
                        },
                        {
                            "label": "Adjacency Matrix",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "V = 5  # vertices 0-4\nmatrix = [[0]*V for _ in range(V)]\nmatrix[0][1] = matrix[0][2] = 1\nmatrix[1][3] = matrix[2][3] = matrix[2][4] = 1\n# O(V²) space — preferred for dense graphs",
                            },
                        },
                    ]
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Breadth-First Search (BFS)"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>BFS explores neighbours level by level using a queue. It finds the <strong>shortest path</strong> (fewest edges) in an unweighted graph and is the basis of social network degree-of-separation analysis.</p>"
                },
            },
            {
                "type": "code_block",
                "h": 10,
                "content": {
                    "language": "python",
                    "code": "from collections import deque\n\ndef bfs(graph, start):\n    visited = {start}\n    queue   = deque([start])\n    order   = []\n    while queue:\n        node = queue.popleft()\n        order.append(node)\n        for neighbour in graph[node]:\n            if neighbour not in visited:\n                visited.add(neighbour)\n                queue.append(neighbour)\n    return order\n\nprint(bfs(G, 'A'))  # A B C D E",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Depth-First Search (DFS)"},
            },
            {
                "type": "code_block",
                "h": 10,
                "content": {
                    "language": "python",
                    "code": "def dfs(graph, node, visited=None):\n    if visited is None:\n        visited = set()\n    visited.add(node)\n    print(node, end=' ')\n    for neighbour in graph[node]:\n        if neighbour not in visited:\n            dfs(graph, neighbour, visited)\n    return visited\n\ndfs(G, 'A')  # A B D C E (order depends on neighbour list)",
                },
            },
            {
                "type": "comparison_table",
                "h": 7,
                "content": {
                    "columns": ["BFS", "DFS"],
                    "rows": [
                        ["Queue", "Stack / Recursion"],
                        ["Level-by-level", "Branch to deepest first"],
                        [
                            "Shortest path (unweighted)",
                            "Topological sort, cycle detection",
                        ],
                        ["O(V + E)", "O(V + E)"],
                        ["More memory (wide graphs)", "Less memory (deep graphs)"],
                    ],
                },
            },
            # OPENART PROMPT: Split diagram showing BFS exploring a graph level by level (highlighted nodes in concentric rings) on the left, and DFS exploring one deep branch then backtracking shown on the right, arrows indicating traversal order, clean white background educational style
            {
                "type": "image",
                "h": 6,
                "content": {
                    "url": "/images/bfs-dfs-comparison.png",
                    "alt": "BFS vs DFS comparison",
                    "caption": "BFS explores level by level; DFS dives deep before backtracking",
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "Which algorithm uses a plain first-in, first-out queue?",
                            "options": ["DFS", "BFS", "Dijkstra", "A*"],
                            "answer": 1,
                            "explanation": "BFS uses a FIFO queue to ensure nodes are visited level by level.",
                        },
                        {
                            "q": "BFS guarantees the shortest path only in:",
                            "options": [
                                "Weighted graphs",
                                "Unweighted graphs",
                                "Trees only",
                                "Directed graphs only",
                            ],
                            "answer": 1,
                            "explanation": "BFS finds the minimum number of edges between two nodes, which equals the shortest path only when all edges have equal (unit) weight.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 17: Capacitors and Energy Storage ───────────────────────────────
def t17(now, aid):
    return tut(
        title="Capacitors: Charge Storage and Energy in Circuits",
        subtitle="Dielectric materials, capacitance, and energy stored in an electric field",
        description="From the physics of parallel-plate capacitors to practical applications in power supply decoupling, filtering and supercapacitors for energy harvesting.",
        category="Electronics Basics",
        tags=[
            "capacitor",
            "capacitance",
            "energy storage",
            "dielectric",
            "supercapacitor",
        ],
        difficulty="beginner",
        mins=25,
        layout=[
            # OPENART PROMPT: Collection of different capacitor types photographed on white background: ceramic disc, electrolytic (cylindrical), tantalum, film, and supercapacitor, labels with type names, professional product photography style
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Capacitors",
                    "subtitle": "Storing energy in the electric field",
                    "image_url": "/images/capacitors-hero.jpg",
                    "overlay_opacity": 0.4,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "What is Capacitance?"},
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "C = \\frac{Q}{V} = \\varepsilon_0 \\varepsilon_r \\frac{A}{d}",
                    "caption": "Capacitance — charge stored per volt; parallel-plate formula",
                },
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Capacitance (C, measured in Farads) describes how much charge a capacitor stores per volt across its terminals. For a parallel-plate capacitor: ε₀ is the permittivity of free space, εᵣ is the relative permittivity of the dielectric, A is plate area, and d is plate separation.</p>"
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Energy Stored"}},
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "E = \\frac{1}{2}CV^2 = \\frac{Q^2}{2C}",
                    "caption": "Energy stored in a charged capacitor",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Types of Capacitors"},
            },
            # OPENART PROMPT: Detailed cross-section illustration of an electrolytic capacitor showing aluminium foil layers, electrolyte soaked paper separator, oxide layer, and aluminium case, with labeled parts, technical cutaway diagram style on white background
            {
                "type": "carousel",
                "h": 8,
                "content": {
                    "slides": [
                        {
                            "image_url": "/images/cap-ceramic.jpg",
                            "title": "Ceramic",
                            "body": "1 pF – 100 µF. General purpose. Non-polarised. SMD 0402 to 1210. Stable over temperature (C0G/NP0) or not (X5R, X7R).",
                        },
                        {
                            "image_url": "/images/cap-electrolytic.jpg",
                            "title": "Electrolytic",
                            "body": "1 µF – 100,000 µF. Polarised. High capacitance for bulk power supply filtering. Watch temperature and voltage rating.",
                        },
                        {
                            "image_url": "/images/cap-film.jpg",
                            "title": "Film",
                            "body": "1 nF – 100 µF. Non-polarised. Excellent stability. Used in audio and RF circuits.",
                        },
                        {
                            "image_url": "/images/cap-supercap.jpg",
                            "title": "Supercapacitor (EDLC)",
                            "body": "1 F – 3000 F. Used for energy harvesting and short-term backup power in IoT devices (e.g. between solar panel charge cycles).",
                        },
                    ]
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Series and Parallel"},
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "\\text{Series: } \\frac{1}{C_{total}} = \\sum \\frac{1}{C_i} \\qquad \\text{Parallel: } C_{total} = \\sum C_i",
                    "caption": "Capacitors in series vs parallel (opposite to resistors!)",
                },
            },
            {
                "type": "note",
                "h": 3,
                "content": {
                    "body": "Capacitors in **parallel** add (more plates in parallel = more storage). Capacitors in **series** reduce (opposite to resistors in series)."
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "A 10 µF capacitor is charged to 5 V. How much energy is stored?",
                            "options": ["125 µJ", "25 µJ", "250 µJ", "50 µJ"],
                            "answer": 0,
                            "explanation": "E = ½CV² = 0.5 × 10×10⁻⁶ × 25 = 125 µJ.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 18: Dynamic Programming ─────────────────────────────────────────
def t18(now, aid):
    return tut(
        title="Dynamic Programming: Memoisation and Tabulation",
        subtitle="Solving overlapping subproblems efficiently — from Fibonacci to knapsack",
        description="Comprehensive guide to dynamic programming: recognising overlapping subproblems and optimal substructure, top-down memoisation, bottom-up tabulation, and classic problems (Fibonacci, coin change, 0/1 knapsack, LCS).",
        category="Computer Algorithms",
        tags=[
            "dynamic programming",
            "memoisation",
            "tabulation",
            "algorithms",
            "knapsack",
        ],
        difficulty="advanced",
        mins=50,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Dynamic Programming",
                    "subtitle": "Remember your subproblems",
                    "image_url": "/images/dp-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "What is Dynamic Programming?"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Dynamic Programming (DP), introduced by Richard Bellman in the 1950s, solves complex problems by breaking them into simpler subproblems and caching their results. It applies when a problem has: (1) <strong>Overlapping subproblems</strong> — the same subproblem is solved multiple times; (2) <strong>Optimal substructure</strong> — the optimal solution contains optimal solutions to its subproblems.</p>"
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Fibonacci: Naïve vs DP"},
            },
            {
                "type": "tabs",
                "h": 14,
                "content": {
                    "tabs": [
                        {
                            "label": "Naïve O(2ⁿ)",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "def fib(n):\n    if n <= 1: return n\n    return fib(n-1) + fib(n-2)\n# fib(40) makes 2^40 ≈ 1 trillion calls!",
                            },
                        },
                        {
                            "label": "Memoisation O(n)",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "from functools import lru_cache\n\n@lru_cache(maxsize=None)\ndef fib(n):\n    if n <= 1: return n\n    return fib(n-1) + fib(n-2)\n# Each subproblem solved once, cached",
                            },
                        },
                        {
                            "label": "Tabulation O(n)",
                            "content": {
                                "type": "code_block",
                                "language": "python",
                                "code": "def fib(n):\n    dp = [0, 1]\n    for i in range(2, n+1):\n        dp.append(dp[i-1] + dp[i-2])\n    return dp[n]\n# Bottom-up, no recursion overhead",
                            },
                        },
                    ]
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "0/1 Knapsack Problem"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>Given n items each with a weight and value, and a knapsack of capacity W, find the maximum value achievable without exceeding W. Each item may be taken at most once.</p>"
                },
            },
            {
                "type": "code_block",
                "h": 10,
                "content": {
                    "language": "python",
                    "code": "def knapsack(weights, values, W):\n    n = len(weights)\n    # dp[i][w] = max value using first i items with capacity w\n    dp = [[0]*(W+1) for _ in range(n+1)]\n    for i in range(1, n+1):\n        for w in range(W+1):\n            dp[i][w] = dp[i-1][w]  # don't take item i\n            if weights[i-1] <= w:\n                dp[i][w] = max(dp[i][w],\n                               dp[i-1][w-weights[i-1]] + values[i-1])\n    return dp[n][W]\n\nprint(knapsack([2,3,4,5],[3,4,5,6], 5))  # 7",
                },
            },
            {
                "type": "math_equation",
                "h": 3,
                "content": {
                    "latex": "dp[i][w] = \\max\\bigl(dp[i-1][w],\\; dp[i-1][w-w_i]+v_i\\bigr)",
                    "caption": "Knapsack recurrence relation",
                },
            },
            {
                "type": "table",
                "h": 5,
                "content": {
                    "headers": ["Problem", "Time", "Space"],
                    "rows": [
                        ["Fibonacci", "O(n)", "O(n)"],
                        ["0/1 Knapsack", "O(nW)", "O(nW)"],
                        ["Coin Change", "O(nA)", "O(A)"],
                        ["LCS", "O(mn)", "O(mn)"],
                    ],
                },
            },
            {
                "type": "quiz",
                "h": 7,
                "content": {
                    "questions": [
                        {
                            "q": "What are the two properties a problem must have for DP to apply?",
                            "options": [
                                "Greedy choice + optimal substructure",
                                "Overlapping subproblems + optimal substructure",
                                "Divide and conquer + memoisation",
                                "Recursion + hashing",
                            ],
                            "answer": 1,
                            "explanation": "DP requires overlapping subproblems (to make caching worthwhile) and optimal substructure (so subproblem solutions compose into a global optimal).",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 19: MQTT Security — TLS and Authentication ──────────────────────
def t19(now, aid):
    return tut(
        title="Securing MQTT: TLS, Authentication, and ACLs",
        subtitle="Harden your IoT message bus against eavesdropping and unauthorised access",
        description="Step-by-step guide to enabling TLS 1.3 on Mosquitto, configuring username/password and certificate-based authentication, topic ACLs, and a Python client that connects over TLS.",
        category="MQTT",
        tags=["MQTT", "security", "TLS", "Mosquitto", "ACL", "authentication"],
        difficulty="advanced",
        mins=45,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Securing MQTT",
                    "subtitle": "TLS, authentication, and access control",
                    "image_url": "/images/mqtt-security-hero.jpg",
                    "overlay_opacity": 0.55,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Why MQTT Security Matters"},
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "warning",
                    "title": "Default Mosquitto is open",
                    "body": "Out of the box, Mosquitto accepts anonymous connections on port 1883 with no encryption. Never expose this to the internet.",
                },
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>Without TLS, anyone on the network path can read MQTT messages and change them, and a broker without authentication lets anyone publish commands to your devices. Enabling TLS and authentication is not optional for production IoT systems.</p>"
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Enabling TLS on Mosquitto"},
            },
            {
                "type": "code_block",
                "h": 8,
                "content": {
                    "language": "bash",
                    "code": "# Generate CA and server certificate (self-signed for testing)\nopenssl genrsa -out ca.key 4096\nopenssl req -new -x509 -days 1826 -key ca.key -out ca.crt\n\nopenssl genrsa -out server.key 2048\nopenssl req -new -key server.key -out server.csr\nopenssl x509 -req -days 730 -in server.csr -CA ca.crt -CAkey ca.key \\\n        -CAcreateserial -out server.crt",
                },
            },
            {
                "type": "code_block",
                "h": 8,
                "content": {
                    "language": "ini",
                    "code": "# /etc/mosquitto/mosquitto.conf\nlistener 8883\nprotocol mqtt\ncafile   /etc/mosquitto/certs/ca.crt\ncertfile /etc/mosquitto/certs/server.crt\nkeyfile  /etc/mosquitto/certs/server.key\ntls_version tlsv1.3\nrequire_certificate false  # set true for mutual TLS\nallow_anonymous false\npassword_file /etc/mosquitto/passwd",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Username / Password Authentication"},
            },
            {
                "type": "code_block",
                "h": 5,
                "content": {
                    "language": "bash",
                    "code": "# Create password file\nmosquitto_passwd -c /etc/mosquitto/passwd device1\nmosquitto_passwd    /etc/mosquitto/passwd device2",
                },
            },
            {"type": "section_heading", "h": 2, "content": {"text": "Topic ACLs"}},
            {
                "type": "code_block",
                "h": 7,
                "content": {
                    "language": "ini",
                    "code": "# /etc/mosquitto/acl\n# device1 can only publish to its own namespace\nuser device1\ntopic write factory/device1/#\ntopic read  factory/device1/#\n\n# dashboard can subscribe to all factory topics\nuser dashboard\ntopic read factory/#",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Python Client with TLS"},
            },
            {
                "type": "code_block",
                "h": 8,
                "content": {
                    "language": "python",
                    "code": "import paho.mqtt.client as mqtt\n\nclient = mqtt.Client()\nclient.username_pw_set('device1', 'secret')\nclient.tls_set(\n    ca_certs='ca.crt',\n    certfile=None,    # set for mutual TLS\n    keyfile=None,\n    tls_version=None  # defaults to TLS 1.2+\n)\nclient.connect('broker.example.com', 8883)\nclient.publish('factory/device1/temp', '23.5', qos=1)",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Security Checklist"},
            },
            {
                "type": "procedure",
                "h": 8,
                "content": {
                    "steps": [
                        {
                            "title": "Disable anonymous access",
                            "body": "Set `allow_anonymous false` in mosquitto.conf.",
                        },
                        {
                            "title": "Enable TLS on port 8883",
                            "body": "Use a CA-signed certificate in production. Let's Encrypt works if the broker has a public FQDN.",
                        },
                        {
                            "title": "Configure ACLs",
                            "body": "Apply least-privilege: devices should only publish to their own namespace and subscribe to command topics.",
                        },
                        {
                            "title": "Rotate credentials",
                            "body": "Use short-lived JWT tokens or regularly rotate device passwords. Revoke compromised credentials immediately.",
                        },
                        {
                            "title": "Monitor and audit",
                            "body": "Enable Mosquitto connection logging. Alert on failed authentication attempts.",
                        },
                    ]
                },
            },
            {
                "type": "quiz",
                "h": 6,
                "content": {
                    "questions": [
                        {
                            "q": "Which port is the MQTT TLS standard port?",
                            "options": ["1883", "8883", "443", "5672"],
                            "answer": 1,
                            "explanation": "Port 8883 is the IANA-assigned port for MQTT over TLS/SSL.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Tutorial 20: Merge Sort and the Master Theorem ───────────────────────────
def t20(now, aid):
    return tut(
        title="Merge Sort and the Master Theorem",
        subtitle="Stable O(n log n) sorting and how to solve divide-and-conquer recurrences",
        description="Deep dive into Merge Sort — the stable, guaranteed O(n log n) sorting algorithm — paired with the Master Theorem for analysing divide-and-conquer recurrences, with Python and Java implementations.",
        category="Computer Algorithms",
        tags=[
            "merge sort",
            "sorting",
            "Master Theorem",
            "recursion",
            "algorithms",
            "stability",
        ],
        difficulty="intermediate",
        mins=30,
        layout=[
            {
                "type": "hero",
                "h": 6,
                "content": {
                    "title": "Merge Sort & Master Theorem",
                    "subtitle": "Guaranteed O(n log n) — always",
                    "image_url": "/images/merge-sort-hero.jpg",
                    "overlay_opacity": 0.5,
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Merge Sort Overview"},
            },
            {
                "type": "paragraph",
                "h": 4,
                "content": {
                    "html": "<p>Merge Sort divides the array in half, recursively sorts each half, then <em>merges</em> the two sorted halves. Unlike Quicksort, it is <strong>stable</strong> (equal elements retain their original order) and guarantees O(n log n) in all cases — there is no worst-case degradation.</p>"
                },
            },
            # OPENART PROMPT: Step-by-step tree diagram showing merge sort dividing [38,27,43,3,9,82,10] into halves recursively, then merging sorted sublists upward, with color-coded merge steps, white background, clean educational infographic style
            {
                "type": "image",
                "h": 7,
                "content": {
                    "url": "/images/merge-sort-tree.png",
                    "alt": "Merge sort division and merge tree",
                    "caption": "Merge sort divides then conquers by merging sorted halves",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "Python Implementation"},
            },
            {
                "type": "code_block",
                "h": 12,
                "content": {
                    "language": "python",
                    "code": "def merge_sort(arr):\n    if len(arr) <= 1:\n        return arr\n    mid   = len(arr) // 2\n    left  = merge_sort(arr[:mid])\n    right = merge_sort(arr[mid:])\n    return merge(left, right)\n\ndef merge(left, right):\n    result = []\n    i = j = 0\n    while i < len(left) and j < len(right):\n        if left[i] <= right[j]:   # <= preserves stability\n            result.append(left[i]); i += 1\n        else:\n            result.append(right[j]); j += 1\n    return result + left[i:] + right[j:]\n\nprint(merge_sort([38, 27, 43, 3, 9, 82, 10]))\n# [3, 9, 10, 27, 38, 43, 82]",
                },
            },
            {
                "type": "section_heading",
                "h": 2,
                "content": {"text": "The Master Theorem"},
            },
            {
                "type": "paragraph",
                "h": 3,
                "content": {
                    "html": "<p>The Master Theorem solves recurrences of the form T(n) = aT(n/b) + f(n), where a ≥ 1, b > 1, and f(n) is the cost of the work done outside the recursive calls.</p>"
                },
            },
            {
                "type": "math_equation",
                "h": 4,
                "content": {
                    "latex": "T(n) = aT\\!\\left(\\frac{n}{b}\\right) + f(n)",
                    "caption": "General divide-and-conquer recurrence",
                },
            },
            {
                "type": "table",
                "h": 6,
                "content": {
                    "headers": ["Case", "Condition", "Result"],
                    "rows": [
                        ["Case 1", "f(n) = O(n^(log_b a − ε))", "T(n) = Θ(n^log_b(a))"],
                        [
                            "Case 2",
                            "f(n) = Θ(n^log_b a)",
                            "T(n) = Θ(n^log_b(a) · log n)",
                        ],
                        ["Case 3", "f(n) = Ω(n^(log_b a + ε))", "T(n) = Θ(f(n))"],
                    ],
                },
            },
            {
                "type": "callout",
                "h": 3,
                "content": {
                    "variant": "info",
                    "title": "Merge Sort recurrence",
                    "body": "T(n) = 2T(n/2) + O(n). Here a=2, b=2, log_b(a)=1. f(n)=O(n)=Θ(n¹) → Case 2 → T(n) = Θ(n log n).",
                },
            },
            {
                "type": "annotated_code",
                "h": 8,
                "content": {
                    "language": "python",
                    "code": "def merge_sort(arr):\n    if len(arr) <= 1:       # BASE CASE: already sorted\n        return arr\n    mid   = len(arr) // 2  # DIVIDE: split in half\n    left  = merge_sort(arr[:mid])   # RECURSE left\n    right = merge_sort(arr[mid:])   # RECURSE right\n    return merge(left, right)       # CONQUER: merge",
                    "annotations": [
                        {"line": 2, "note": "Base case — prevents infinite recursion"},
                        {"line": 3, "note": "Integer division gives ⌊n/2⌋"},
                        {
                            "line": 6,
                            "note": "Two recursive calls → a=2 in Master Theorem",
                        },
                        {"line": 7, "note": "Merge step costs O(n) → f(n)=O(n)"},
                    ],
                },
            },
            {
                "type": "quiz",
                "h": 8,
                "content": {
                    "questions": [
                        {
                            "q": "Why is Merge Sort preferred over Quicksort when stability is required?",
                            "options": [
                                "It is faster",
                                "Equal elements maintain their original relative order",
                                "It uses less memory",
                                "It is simpler to implement",
                            ],
                            "answer": 1,
                            "explanation": "Merge Sort is stable because the merge step uses ≤ (not <), preserving the relative order of equal elements.",
                        },
                        {
                            "q": "What is the space complexity of the standard top-down Merge Sort?",
                            "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
                            "answer": 2,
                            "explanation": "Merge Sort requires O(n) auxiliary space for the temporary arrays used during merging.",
                        },
                    ]
                },
            },
        ],
        now=now,
        author_id=aid,
    )


# ── Main ─────────────────────────────────────────────────────────────────────
def build_all(now, aid):
    return [
        t1(now, aid),
        t2(now, aid),
        t3(now, aid),
        t4(now, aid),
        t5(now, aid),
        t6(now, aid),
        t7(now, aid),
        t8(now, aid),
        t9(now, aid),
        t10(now, aid),
        t11(now, aid),
        t12(now, aid),
        t13(now, aid),
        t14(now, aid),
        t15(now, aid),
        t16(now, aid),
        t17(now, aid),
        t18(now, aid),
        t19(now, aid),
        t20(now, aid),
    ]


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(description="Add the 20 example tutorials.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--author",
        metavar="USERNAME",
        help="submit each tutorial for review as this author, editor or admin; "
        "a tutorial whose address exists is left alone (safe on a live site)",
    )
    mode.add_argument(
        "--dev",
        action="store_true",
        help="development only: replace each tutorial by its address and publish it",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="with --author: make the changes (default: only show them)",
    )
    return parser.parse_args()


def _check(tutorials):
    if (
        PageTreeIn
    ):  # the checks a save from the builder goes through, before anything changes
        for item in tutorials:
            PageTreeIn.model_validate(item["version"]["page_tree"])


def submit_for_review(db, now, username, apply):
    """Add each tutorial that isn't there yet as a draft submitted for review. Deletes nothing."""
    author = db.users.find_one(
        {"username": username, "role": {"$in": ["author", "editor", "admin"]}}
    )
    if not author:
        sys.exit(f"No author, editor or admin with username {username!r}.")
    aid = str(author["_id"])
    tutorials = build_all(now, aid)
    _check(tutorials)
    tracks = {
        t["name"].strip().lower(): t["_id"] for t in db.tracks.find({}, {"name": 1})
    }
    act = "" if apply else "would "
    print(f"Tutorials (submitted for review by {username})")
    for item in tutorials:
        t, ver = item["tutorial"], item["version"]
        if db.tutorials.find_one({"slug": t["slug"]}, {"_id": 1}):
            print(f"  exists   {t['slug']}")
            continue
        print(f"  {act}add      {t['slug']} ({t['category']})")
        if not apply:
            continue
        # As the API stores a submitted draft
        t.update(
            {
                "status": "in_review",
                "published_version_id": None,
                "track_id": tracks.get(t["category"].strip().lower()),
                "workflow": {
                    "submitted_at": now,
                    "submitted_by": aid,
                    "review_version_id": ver["_id"],
                    "review_version_number": 1,
                },
            }
        )
        t.pop("published_at", None)
        db.versions.insert_one(ver)
        db.tutorials.insert_one(t)
    print(
        "Done. They wait in the review queue."
        if apply
        else "Nothing changed. Run again with --apply to add them."
    )


def replace_and_publish(db, now):
    """Development only: delete each tutorial with the same address, then publish the new one."""
    # Find or create an admin author
    admin = db.users.find_one({"role": "admin"})
    if admin:
        aid = admin["_id"]
        print(f"Using admin: {admin.get('username', aid)}")
    else:
        aid = ObjectId()
        db.users.insert_one(
            {
                "_id": aid,
                "username": "seed_admin",
                "role": "admin",
                "email": "seed@techlearn.local",
                "created_at": now,
            }
        )
        print(f"Created placeholder admin: {aid}")

    tutorials = build_all(now, str(aid))
    _check(tutorials)
    tracks = {
        t["name"].strip().lower(): t["_id"] for t in db.tracks.find({}, {"name": 1})
    }
    inserted = 0

    for item in tutorials:
        t = item["tutorial"]
        ver = item["version"]
        slug = t["slug"]

        # Remove existing
        existing = db.tutorials.find_one({"slug": slug})
        if existing:
            db.versions.delete_many({"tutorial_id": existing["_id"]})
            db.tutorials.delete_one({"_id": existing["_id"]})
            print(f"  Replaced: {slug}")

        # Insert version (page_tree embedded)
        db.versions.insert_one(ver)

        # Insert tutorial, linked to its track by ID when one has its name
        t["track_id"] = tracks.get(t["category"].strip().lower())
        db.tutorials.insert_one(t)
        inserted += 1
        print(f"  Inserted [{inserted:02d}/20]: {t['title']}")

    print(f"\nDone. {inserted} tutorials seeded into '{DB_NAME}'.")


def main():
    args = _parse_args()
    if args.dev and args.apply:
        sys.exit(
            "--apply goes with --author; --dev changes the database straight away."
        )
    if not MONGO_URI:
        sys.exit(
            "Set MONGO_URI, or run this inside the tutorial-svc container (see the top of this file)."
        )
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    now = datetime.now(UTC)
    if args.dev:
        replace_and_publish(db, now)
    else:
        submit_for_review(db, now, args.author, args.apply)
    client.close()


if __name__ == "__main__":
    main()
