"""Match the site's tracks to its tutorials, and add tutorials for the Vue and
Security tracks as drafts waiting for review. Run once, after the release that
brings utils/default_tracks.py.

Runs inside the tutorial-svc container, which has the database settings and the
page-tree checks the builder's saves go through:

    docker exec -i techlearn-tutorial-svc python - --author <username> < scripts/data/home_tracks_2026_12.py
    docker exec -i techlearn-tutorial-svc python - --author <username> --apply < scripts/data/home_tracks_2026_12.py

Without --apply it only prints what it would do. It never touches a published
tutorial, and running it twice changes nothing the second time:

- each track in DEFAULT_TRACKS gets that name, description, colour and order,
  and is added if missing;
- a track whose name changes takes its tutorials with it, as in the admin page;
- the tracks in RETIRED_TRACKS are deleted, unless a published tutorial is
  filed under one (then it is kept and named in the output);
- each tutorial below is added as a draft submitted for review by --author
  (an author, editor or admin), unless a tutorial with its slug exists. An
  editor approves it and an admin publishes it, as for any submission.
"""

import argparse
import re
import sys
from datetime import UTC, datetime

from bson import ObjectId
from pymongo import MongoClient

sys.path.insert(0, "/app")
from config import settings  # noqa: E402
from models.page_tree import PageTreeIn  # noqa: E402
from utils.default_tracks import DEFAULT_TRACKS, RETIRED_TRACKS  # noqa: E402
from utils.home_counts import TRACKS_CACHE_KEY  # noqa: E402


def _markdown(html: str) -> str:
    """The few tags the text below uses, as the Markdown a paragraph block reads."""
    for tag, mark in (("code", "`"), ("strong", "**"), ("em", "*")):
        html = re.sub(
            rf"<{tag}>(.*?)</{tag}>",
            lambda m, mark=mark: f"{mark}{m.group(1)}{mark}",
            html,
        )
    return re.sub(r"</?p>", "", html).strip()


def _block(
    kind: str, props: dict, y: int = 0, h: int = 4, order: int = 0, children=None
) -> dict:
    return {
        "id": str(ObjectId()),
        "type": kind,
        "grid": {"x": 0, "y": y, "w": 12, "h": h},
        "display_order": order,
        "visible": True,
        "style": None,
        "props": props,
        "children": children or [],
    }


def _viewer_props(kind: str, props: dict) -> tuple[dict, list]:
    """The props as the viewer's block reads them (frontend/src/components/viewer/
    blocks), from the shorter form the tutorials below are written in."""
    if kind == "hero":
        return {
            **props,
            "subtitleVisible": True,
        }, []  # a missing Boolean prop reads as false
    if kind == "callout" and "title" in props:
        # The callout shows a short badge, not a title: the title leads the text.
        return {
            "variant": props["variant"],
            "body": f"**{props['title']}.** {props['body']}",
        }, []
    if kind == "paragraph" and "html" in props:
        return {"text": _markdown(props["html"])}, []
    if kind == "table" and "headers" in props:
        keys = [f"c{i}" for i in range(len(props["headers"]))]
        return {
            "columns": [
                {"key": k, "label": label}
                for k, label in zip(keys, props["headers"], strict=True)
            ],
            "rows": [dict(zip(keys, row, strict=False)) for row in props["rows"]],
            "bordered": True,
        }, []
    if kind == "procedure":  # step text is plain, not Markdown
        return {
            "steps": [
                {"title": st["title"], "body": st["body"].replace("`", "")}
                for st in props["steps"]
            ]
        }, []
    if kind == "quiz":  # plain text too
        return {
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
        }, []
    if kind == "tabs":
        tabs, children = [], []
        for tab in props["tabs"]:
            content = dict(tab["content"])
            child = _block(content.pop("type"), content)
            children.append(child)
            tabs.append(
                {
                    "id": str(ObjectId()),
                    "label": tab["label"],
                    "blockIds": [child["id"]],
                }
            )
        return {"tabs": tabs}, children
    if kind == "accordion":
        items, children = [], []
        for item in props["items"]:
            child = _block("paragraph", {"text": item["body"]})
            children.append(child)
            items.append(
                {
                    "id": str(ObjectId()),
                    "title": item["title"],
                    "blockIds": [child["id"]],
                }
            )
        return {"items": items, "multiple": True}, children
    return props, []


def blocks(layout: list[dict]) -> list[dict]:
    """Stack blocks down the page, as the builder does."""
    out, y, section = [], 0, 0
    for i, b in enumerate(layout):
        h = b.pop("h", 4)
        kind = b.pop("type")
        props, children = _viewer_props(kind, b)
        if (
            kind == "section_heading"
        ):  # numbered in order; the viewer shows "01" for each otherwise
            section += 1
            props = {**props, "number": f"{section:02d}"}
        out.append(_block(kind, props, y, h, i, children))
        y += h
    return out


# ── Tutorials ────────────────────────────────────────────────────────────────

VUE_REACTIVITY = {
    "title": "Vue 3 Reactivity: ref, reactive and computed",
    "subtitle": "How a Vue page keeps up with its data",
    "description": "The three tools behind every Vue 3 page that updates itself: ref for single values, reactive for objects, and computed for values worked out from others.",
    "category": "Vue",
    "difficulty": "beginner",
    "minutes": 20,
    "tags": ["Vue 3", "reactivity", "ref", "reactive", "computed", "watch"],
    "layout": [
        {
            "type": "hero",
            "h": 6,
            "title": "Vue 3 Reactivity",
            "subtitle": "ref, reactive and computed",
        },
        {"type": "section_heading", "h": 2, "text": "Why a page needs reactivity"},
        {
            "type": "paragraph",
            "h": 4,
            "html": "<p>A dashboard shows values that change: a temperature, a count of devices online, a button that is busy. Without help you would find every place a value appears and update it by hand each time it changes. Vue's reactivity does that for you: you change the data, and every part of the page that uses it updates.</p>",
        },
        {"type": "section_heading", "h": 2, "text": "ref: one value"},
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p><code>ref()</code> wraps a single value, such as a number, a string or a true/false flag. In your script you read and change it through <code>.value</code>; in the template Vue unwraps it for you.</p>",
        },
        {
            "type": "code_block",
            "h": 10,
            "language": "html",
            "code": "<script setup>\nimport { ref } from 'vue'\n\nconst count = ref(0)\n\nfunction add() {\n  count.value++        // in the script: .value\n}\n</script>\n\n<template>\n  <button @click=\"add\">Pressed {{ count }} times</button>  <!-- no .value here -->\n</template>",
        },
        {
            "type": "callout",
            "h": 3,
            "variant": "info",
            "title": "The most common slip",
            "body": "Writing `count++` in the script changes nothing on the page: `count` is the box, `count.value` is what is inside it.",
        },
        {"type": "section_heading", "h": 2, "text": "reactive: an object"},
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p><code>reactive()</code> makes a whole object reactive, so you use its properties directly, without <code>.value</code>. It only accepts objects, and you must not replace the object itself: change its properties instead.</p>",
        },
        {
            "type": "tabs",
            "h": 12,
            "tabs": [
                {
                    "label": "With ref",
                    "content": {
                        "type": "code_block",
                        "language": "js",
                        "code": "const reading = ref({ temp: 21.5, hum: 48 })\n\nreading.value.temp = 22.1                 // change one field\nreading.value = { temp: 23.0, hum: 50 }   // or replace it all: fine",
                    },
                },
                {
                    "label": "With reactive",
                    "content": {
                        "type": "code_block",
                        "language": "js",
                        "code": "const reading = reactive({ temp: 21.5, hum: 48 })\n\nreading.temp = 22.1                       // change one field\n// reading = { temp: 23.0 }  -> the page stops updating\nObject.assign(reading, { temp: 23.0, hum: 50 })  // replace the fields instead",
                    },
                },
            ],
        },
        {
            "type": "table",
            "h": 6,
            "headers": ["", "ref", "reactive"],
            "rows": [
                ["Holds", "Any value", "Objects and arrays only"],
                ["Read in the script", "count.value", "reading.temp"],
                ["Replace the whole thing", "Yes", "No: change its properties"],
                ["A good default", "Yes", "For a group of related fields"],
            ],
        },
        {
            "type": "section_heading",
            "h": 2,
            "text": "computed: values worked out from others",
        },
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p>Some values are never set directly: they follow from others. A sensor sends Celsius, and you also want Fahrenheit. <code>computed()</code> works the value out, remembers it, and works it out again only when something it uses changes.</p>",
        },
        {
            "type": "code_block",
            "h": 10,
            "language": "js",
            "code": "import { ref, computed } from 'vue'\n\nconst celsius = ref(21.5)\nconst fahrenheit = computed(() => celsius.value * 9 / 5 + 32)\nconst tooHot = computed(() => celsius.value > 30)\n\ncelsius.value = 31\nconsole.log(fahrenheit.value)  // 87.8\nconsole.log(tooHot.value)      // true",
        },
        {
            "type": "section_heading",
            "h": 2,
            "text": "watch: doing something when a value changes",
        },
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p>A computed value should only return something; it should never send a request or write to storage. When a change should <em>cause</em> something, use <code>watch()</code>.</p>",
        },
        {
            "type": "code_block",
            "h": 8,
            "language": "js",
            "code": "import { watch } from 'vue'\n\nwatch(tooHot, (hot) => {\n  if (hot) console.warn('Above 30 °C: check the fan')\n})",
        },
        {
            "type": "note",
            "h": 3,
            "body": "Rule of thumb: if you are calculating something, use `computed`. If you are reacting to a change with an action, use `watch`.",
        },
        {
            "type": "quiz",
            "h": 8,
            "questions": [
                {
                    "q": "In <script setup>, count = ref(0). Which line adds one?",
                    "options": [
                        "count++",
                        "count.value++",
                        "count.set(count + 1)",
                        "this.count++",
                    ],
                    "answer": 1,
                    "explanation": "A ref holds its value in .value. The template unwraps it, the script does not.",
                },
                {
                    "q": "state = reactive({ on: false }). Which change keeps the page updating?",
                    "options": [
                        "state = { on: true }",
                        "state.value.on = true",
                        "state.on = true",
                        "reactive(state).on = true",
                    ],
                    "answer": 2,
                    "explanation": "Change the properties of a reactive object; replacing the object breaks the link to the page.",
                },
                {
                    "q": "You want the average of the last ten readings shown on the page. What do you use?",
                    "options": [
                        "computed",
                        "watch",
                        "A plain function called from setInterval",
                        "reactive",
                    ],
                    "answer": 0,
                    "explanation": "It is a value worked out from other values, so computed: cached, and refreshed when the readings change.",
                },
            ],
        },
    ],
}

VUE_DASHBOARD = {
    "title": "A Live Sensor Dashboard in Vue 3",
    "subtitle": "Show an ESP32's readings in the browser as they arrive",
    "description": "Subscribe to an MQTT topic from the browser over WebSockets, keep the latest reading in a composable, and show it in a card that says when the data has gone stale.",
    "category": "Vue",
    "difficulty": "intermediate",
    "minutes": 35,
    "tags": ["Vue 3", "MQTT", "WebSockets", "ESP32", "composables", "dashboard"],
    "layout": [
        {
            "type": "hero",
            "h": 6,
            "title": "A Live Sensor Dashboard",
            "subtitle": "Vue 3, MQTT over WebSockets, and an ESP32",
        },
        {
            "type": "paragraph",
            "h": 4,
            "html": '<p>Picture an ESP32 with a DHT22 sensor that publishes temperature and humidity as JSON, such as <code>{"temp": 22.4, "hum": 51}</code>, to the MQTT topic <code>techlearn/esp32/dht22</code> every five seconds. Here you show those readings in a browser page that updates as each one arrives. If you have no ESP32 to hand, you can publish test messages yourself; the last step shows how.</p>',
        },
        {
            "type": "callout",
            "h": 4,
            "variant": "info",
            "title": "What you need",
            "body": "Node.js 20 or later, and the reactivity basics from *Vue 3 Reactivity: ref, reactive and computed*.",
        },
        {
            "type": "section_heading",
            "h": 2,
            "text": "Browsers speak MQTT over WebSockets",
        },
        {
            "type": "paragraph",
            "h": 4,
            "html": "<p>A browser cannot open the plain TCP connection an ESP32 uses on port 1883. Most brokers also accept MQTT over WebSockets, which a browser can open. The public HiveMQ test broker listens for secure WebSockets at <code>wss://broker.hivemq.com:8884/mqtt</code>, and the <code>mqtt</code> package works in the browser.</p>",
        },
        {
            "type": "procedure",
            "h": 10,
            "steps": [
                {
                    "title": "Create the project",
                    "body": "Run `npm create vue@latest sensor-dashboard`, accept the defaults, then `cd sensor-dashboard`.",
                },
                {"title": "Add the MQTT client", "body": "Run `npm install mqtt`."},
                {
                    "title": "Add the composable and the card",
                    "body": "Create `src/composables/useMqttTopic.js` and `src/components/SensorCard.vue` from the code below, and put `<SensorCard />` in `App.vue`.",
                },
                {
                    "title": "Run it",
                    "body": "Run `npm run dev` and open the address it prints.",
                },
            ],
        },
        {
            "type": "section_heading",
            "h": 2,
            "text": "A composable that follows one topic",
        },
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p>A composable is a function that sets up reactive state and its own clean-up. This one connects, subscribes, keeps the latest message and the connection state, and disconnects when the component that uses it goes away.</p>",
        },
        {
            "type": "code_block",
            "h": 22,
            "language": "js",
            "code": "// src/composables/useMqttTopic.js\nimport { ref, onUnmounted } from 'vue'\nimport mqtt from 'mqtt'\n\nexport function useMqttTopic(url, topic) {\n  const message = ref(null)      // the last payload, parsed\n  const receivedAt = ref(null)   // when it arrived\n  const status = ref('connecting')\n\n  const client = mqtt.connect(url, { reconnectPeriod: 2000 })\n\n  client.on('connect', () => {\n    status.value = 'connected'\n    client.subscribe(topic)\n  })\n  client.on('reconnect', () => { status.value = 'reconnecting' })\n  client.on('offline', () => { status.value = 'offline' })\n\n  client.on('message', (_topic, payload) => {\n    try {\n      message.value = JSON.parse(payload.toString())\n      receivedAt.value = new Date()\n    } catch {\n      // not JSON: ignore it rather than break the page\n    }\n  })\n\n  onUnmounted(() => client.end())\n  return { message, receivedAt, status }\n}",
        },
        {
            "type": "section_heading",
            "h": 2,
            "text": "A card that admits when data is old",
        },
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p>A dashboard that keeps showing the last value after the sensor has stopped is worse than one that shows nothing. The card compares the time of the last reading with a clock that ticks every second, and says so once the reading is more than 15 seconds old, three missed messages.</p>",
        },
        {
            "type": "code_block",
            "h": 28,
            "language": "html",
            "code": "<!-- src/components/SensorCard.vue -->\n<script setup>\nimport { ref, computed, onMounted, onUnmounted } from 'vue'\nimport { useMqttTopic } from '../composables/useMqttTopic'\n\nconst { message, receivedAt, status } = useMqttTopic(\n  'wss://broker.hivemq.com:8884/mqtt',\n  'techlearn/esp32/dht22',\n)\n\nconst now = ref(Date.now())\nlet timer\nonMounted(() => { timer = setInterval(() => { now.value = Date.now() }, 1000) })\nonUnmounted(() => clearInterval(timer))\n\nconst ageSeconds = computed(() =>\n  receivedAt.value ? Math.round((now.value - receivedAt.value) / 1000) : null)\nconst stale = computed(() => ageSeconds.value === null || ageSeconds.value > 15)\n</script>\n\n<template>\n  <section class=\"card\" :class=\"{ stale }\">\n    <h2>Workshop</h2>\n    <p v-if=\"!message\">Waiting for the first reading ({{ status }})</p>\n    <template v-else>\n      <p class=\"value\">{{ message.temp.toFixed(1) }} °C · {{ message.hum.toFixed(0) }} %</p>\n      <p>{{ stale ? `No reading for ${ageSeconds} s` : `Updated ${ageSeconds} s ago` }}</p>\n    </template>\n  </section>\n</template>\n\n<style scoped>\n.card  { border: 1px solid #ccd; border-radius: 6px; padding: 16px; max-width: 320px; }\n.value { font-size: 2rem; margin: 8px 0; }\n.stale { opacity: 0.6; }\n</style>",
        },
        {
            "type": "callout",
            "h": 4,
            "variant": "warning",
            "title": "A public broker is public",
            "body": "Anyone can read and publish on broker.hivemq.com, including on your topic. It is fine for learning; for anything real, run your own broker with TLS, a password for each device, and rules on who may read and publish each topic.",
        },
        {"type": "section_heading", "h": 2, "text": "No ESP32? Publish test readings"},
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p>With the Mosquitto command-line tools installed, send a reading by hand and watch the card change. Stop sending, and after 15 seconds the card says the data is old.</p>",
        },
        {
            "type": "code_block",
            "h": 4,
            "language": "bash",
            "code": 'mosquitto_pub -h broker.hivemq.com -t techlearn/esp32/dht22 -m \'{"temp": 22.4, "hum": 51}\'',
        },
        {
            "type": "quiz",
            "h": 8,
            "questions": [
                {
                    "q": "Why does the page connect to port 8884 rather than 1883?",
                    "options": [
                        "8884 is faster",
                        "A browser can only open WebSocket connections, and the broker serves MQTT over secure WebSockets on 8884",
                        "1883 needs a password",
                        "The ESP32 uses 8884",
                    ],
                    "answer": 1,
                    "explanation": "Browsers cannot open raw TCP sockets; MQTT reaches them over WebSockets.",
                },
                {
                    "q": "What happens to the MQTT connection when the card is removed from the page?",
                    "options": [
                        "It stays open until the tab closes",
                        "onUnmounted calls client.end(), which closes it",
                        "Vue closes every connection by itself",
                        "The broker closes it after a minute",
                    ],
                    "answer": 1,
                    "explanation": "The composable registers its own clean-up with onUnmounted.",
                },
                {
                    "q": "Why does the card keep a `now` value that ticks every second?",
                    "options": [
                        "To animate the number",
                        "So the age of the reading, a computed value, is worked out again as time passes",
                        "To reconnect every second",
                        "MQTT needs a heartbeat from the page",
                    ],
                    "answer": 1,
                    "explanation": "A computed value only updates when something it reads changes; the ticking `now` is that something.",
                },
            ],
        },
    ],
}

PASSWORD_STORAGE = {
    "title": "Storing Passwords Safely: Salted, Slow Hashes",
    "subtitle": "What to keep in the database so a leak doesn't give away the passwords",
    "description": "Why plain hashes are cracked in minutes, what a salt and a slow hash each add, and how to store, check and upgrade passwords with Argon2id in Python.",
    "category": "Security",
    "difficulty": "intermediate",
    "minutes": 25,
    "tags": ["passwords", "hashing", "Argon2", "bcrypt", "salt", "Python"],
    "layout": [
        {
            "type": "hero",
            "h": 6,
            "title": "Storing Passwords Safely",
            "subtitle": "Salted, slow hashes",
        },
        {
            "type": "paragraph",
            "h": 4,
            "html": "<p>Plan for the day your database is copied by someone else. What they can do with the users table then depends on one decision: how you stored the passwords. Many people reuse a password, so a leak from a sensor dashboard can open their e-mail.</p>",
        },
        {
            "type": "table",
            "h": 7,
            "headers": ["What you store", "What an attacker with the database can do"],
            "rows": [
                ["The password itself", "Read every password at once."],
                [
                    "The password, encrypted",
                    "Find the key, which usually sits on the same server, and read every password.",
                ],
                [
                    "A fast hash (MD5, SHA-256)",
                    "Guess billions of passwords a second on a graphics card; identical passwords share a hash.",
                ],
                [
                    "A fast hash with a salt",
                    "Still guess billions a second, but one user at a time.",
                ],
                [
                    "A slow, salted hash (Argon2id, bcrypt)",
                    "Make each guess cost real time and memory; strong passwords stay out of reach.",
                ],
            ],
        },
        {"type": "section_heading", "h": 2, "text": "A salt makes each hash unique"},
        {
            "type": "paragraph",
            "h": 3,
            "html": "<p>A hash turns a password into a fixed string, and the same password always gives the same hash. So an attacker can hash a list of common passwords once and look every user up in it. A <strong>salt</strong> is a random value stored next to each hash and mixed into it: the same password now gives a different hash for every user, and each one must be attacked on its own.</p>",
        },
        {
            "type": "code_block",
            "h": 9,
            "language": "python",
            "code": 'import hashlib, os\n\nhashlib.sha256(b"sunshine").hexdigest()   # the same for every user with this password\n\nsalt = os.urandom(16)                        # 16 random bytes, new for each user\nhashlib.sha256(salt + b"sunshine").hexdigest()  # different for each user\n\n# Better, but SHA-256 is still far too fast: don\'t stop here.',
        },
        {
            "type": "section_heading",
            "h": 2,
            "text": "A slow hash makes each guess expensive",
        },
        {
            "type": "paragraph",
            "h": 4,
            "html": "<p>Password hashes are built to be slow on purpose, and Argon2id also needs a lot of memory for each guess, which takes away most of a graphics card's advantage. Checking one password at sign-in takes a fraction of a second, which nobody notices; trying billions takes years. The OWASP Password Storage Cheat Sheet recommends <strong>Argon2id</strong>; where it is not available, scrypt; and bcrypt only for older systems.</p>",
        },
        {
            "type": "code_block",
            "h": 20,
            "language": "python",
            "code": '# pip install argon2-cffi\nfrom argon2 import PasswordHasher\nfrom argon2.exceptions import VerifyMismatchError\n\nph = PasswordHasher()   # Argon2id, with a random salt for every hash\n\n# Sign-up: store only this string. Salt and settings are inside it.\nstored = ph.hash("correct horse battery staple")\n# \'$argon2id$v=19$m=65536,t=3,p=4$...\'\n\n# Sign-in:\ndef check(stored: str, attempt: str) -> bool:\n    try:\n        ph.verify(stored, attempt)\n    except VerifyMismatchError:\n        return False\n    return True\n\n# After a successful sign-in, upgrade hashes made with older settings:\nif check(stored, "correct horse battery staple") and ph.check_needs_rehash(stored):\n    stored = ph.hash("correct horse battery staple")  # save the new one',
        },
        {
            "type": "callout",
            "h": 4,
            "variant": "warning",
            "title": "Don't write your own",
            "body": "Use a maintained library. It generates the salt, stores the settings with the hash, and compares in constant time, so the time a wrong guess takes gives nothing away.",
        },
        {"type": "section_heading", "h": 2, "text": "Questions that come up"},
        {
            "type": "accordion",
            "h": 10,
            "items": [
                {
                    "title": "How slow is slow enough?",
                    "body": "OWASP's minimum for Argon2id is 19 MiB of memory, 2 passes and 1 lane. The argon2-cffi defaults (64 MiB, 3 passes, 4 lanes) are above it. Aim for about a quarter to half a second per check on your own server.",
                },
                {
                    "title": "What about bcrypt?",
                    "body": "OWASP lists it for older systems, after Argon2id and scrypt, with a work factor of at least 10. It reads only the first 72 bytes of a password, so very long passphrases are cut short.",
                },
                {
                    "title": "What is a pepper?",
                    "body": "A secret added to every password before hashing, kept outside the database, for example in an environment variable. It helps if only the database leaks. It is an extra, not a replacement for a slow hash.",
                },
                {
                    "title": "Does this stop people guessing at the sign-in form?",
                    "body": "No. Limit attempts per account and per address, and lock or slow down after repeated failures.",
                },
            ],
        },
        {
            "type": "quiz",
            "h": 8,
            "questions": [
                {
                    "q": "Two users choose the same password. With salted hashes, their stored hashes are…",
                    "options": [
                        "The same",
                        "Different",
                        "The same until one signs in",
                        "Empty",
                    ],
                    "answer": 1,
                    "explanation": "Each user has their own random salt, so the hashes differ.",
                },
                {
                    "q": "Why is SHA-256 a poor choice for storing passwords, even with a salt?",
                    "options": [
                        "It can be reversed",
                        "It is too fast, so guesses are cheap",
                        "It is too long to store",
                        "It cannot take a salt",
                    ],
                    "answer": 1,
                    "explanation": "Hashes can't be reversed, but a fast hash lets an attacker try billions of guesses a second.",
                },
                {
                    "q": "Where is the salt kept with argon2-cffi?",
                    "options": [
                        "In a separate secret file",
                        "Inside the stored hash string",
                        "In the user's browser",
                        "Nowhere: it isn't needed to check a password",
                    ],
                    "answer": 1,
                    "explanation": "The encoded string holds the algorithm, settings, salt and hash, so verify() has everything it needs.",
                },
            ],
        },
    ],
}

TUTORIALS = [VUE_REACTIVITY, VUE_DASHBOARD, PASSWORD_STORAGE]


def slugify(title: str) -> str:
    import re

    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", title.lower())).strip("-")


# ── Run ──────────────────────────────────────────────────────────────────────


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--author", required=True, help="username who submits the new tutorials"
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="make the changes (default: only show them)",
    )
    args = parser.parse_args()
    act = "" if args.apply else "would "
    now = datetime.now(UTC)
    db = MongoClient(settings.mongo_uri)[settings.mongo_db_name]

    author = db.users.find_one(
        {"username": args.author, "role": {"$in": ["author", "editor", "admin"]}}
    )
    if not author:
        print(f"No author, editor or admin with username {args.author!r}.")
        return 1

    # Check every tutorial before changing anything.
    built = []
    for t in TUTORIALS:
        tree = {
            "schema_version": "1.8",  # blockMigrations.ts: the shapes written here
            "canvas_max_width": None,
            "layout": blocks([dict(b) for b in t["layout"]]),
        }
        PageTreeIn.model_validate(
            tree
        )  # the same checks a save from the builder goes through
        built.append((t, tree))

    published = {
        c.lower()
        for c in db.tutorials.distinct("category", {"status": "published"})
        if isinstance(c, str)
    }

    print("Tracks")
    for track in DEFAULT_TRACKS:
        fields = {k: track[k] for k in ("name", "description", "color", "order")}
        existing = db.tracks.find_one({"slug": track["slug"]})
        if not existing:
            print(f"  {act}add      {track['slug']}")
            if args.apply:
                db.tracks.insert_one({**track, "created_at": now, "updated_at": now})
        elif any(existing.get(k) != v for k, v in fields.items()):
            print(f"  {act}update   {track['slug']}")
            if args.apply:
                db.tracks.update_one(
                    {"_id": existing["_id"]}, {"$set": {**fields, "updated_at": now}}
                )
                if existing.get("name") != track["name"]:
                    # As a rename in the admin page does: the track's tutorials follow it.
                    db.tutorials.update_many(
                        {
                            "$or": [
                                {"track_id": existing["_id"]},
                                {"track_id": None, "category": existing.get("name")},
                            ]
                        },
                        {
                            "$set": {
                                "category": track["name"],
                                "track_id": existing["_id"],
                            }
                        },
                    )
        else:
            print(f"  as it is {track['slug']}")
    for slug in RETIRED_TRACKS:
        existing = db.tracks.find_one({"slug": slug})
        if not existing:
            continue
        if existing.get("name", "").lower() in published:
            print(
                f"  keep     {slug}: published tutorials are filed under {existing['name']!r}"
            )
            continue
        print(f"  {act}retire   {slug}")
        if args.apply:
            db.tracks.delete_one({"_id": existing["_id"]})
            db.tutorials.update_many(
                {"track_id": existing["_id"]}, {"$set": {"track_id": None}}
            )

    print(f"Tutorials (submitted for review by {args.author})")
    for t, tree in built:
        slug = slugify(t["title"])
        if db.tutorials.find_one({"slug": slug}, {"_id": 1}):
            print(f"  exists   {slug}")
            continue
        print(f"  {act}add      {slug} ({t['category']}, {len(tree['layout'])} blocks)")
        if not args.apply:
            continue
        tut_id, ver_id = ObjectId(), ObjectId()
        db.versions.insert_one(
            {
                "_id": ver_id,
                "tutorial_id": tut_id,
                "version_number": 1,
                "label": "Initial draft",
                "type": "manual",
                "created_by": str(author["_id"]),
                "created_at": now,
                "page_tree": tree,
            }
        )
        db.tutorials.insert_one(
            {
                "_id": tut_id,
                "slug": slug,
                "title": t["title"],
                "subtitle": t["subtitle"],
                "description": t["description"],
                "category": t["category"],
                "tags": t["tags"],
                "track_id": (
                    db.tracks.find_one({"name": t["category"]}, {"_id": 1}) or {}
                ).get("_id"),
                "author_id": str(author["_id"]),
                "status": "in_review",  # as the API stores it
                "current_version_id": ver_id,
                "published_version_id": None,
                "search_text": f"{t['title']} {t['subtitle']} {t['description']} {' '.join(t['tags'])}",
                "metadata": {
                    "difficulty": t["difficulty"],
                    "read_time_minutes": t["minutes"],
                },
                "workflow": {
                    "submitted_at": now,
                    "submitted_by": str(author["_id"]),
                    "review_version_id": ver_id,
                    "review_version_number": 1,
                },
                "interactivity_rules": [],
                "created_at": now,
                "updated_at": now,
            }
        )

    if args.apply:
        import redis

        redis.Redis.from_url(settings.redis_cache_url or settings.redis_url).delete(
            TRACKS_CACHE_KEY
        )
        print(
            "Done. The home page shows the new tracks now; Vue and Security fill as their tutorials are published."
        )
    else:
        print("Nothing changed. Run again with --apply to make these changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
