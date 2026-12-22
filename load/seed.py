"""Seed a throwaway TechLearn stack for the k6 load tests (load/README.md).

Writes, straight into MongoDB:
  - LOAD_TUTORIALS published tutorials (default 10,000, TRD CAP-2), each with a
    published version holding a page tree of about 25 blocks, and search text
  - LOAD_AUTHORS authors (default 20), each with a draft tutorial to save
  - LOAD_STUDENTS students (default 200), who post reading progress
  - LOAD_PROGRESS progress records from past readers (default 20,000), so the
    home page's statistics have something to count
  - a test MQTT broker, mqtt://loadbroker:1883, that mqtt-svc subscribes to

and prints JSON for k6 on stdout: slugs, IDs, an access token per author and
student, and the broker's ID.

Runs inside auth-svc, which has pymongo and the key that signs access tokens
(ADR-0029), so the tokens are signed the way auth-svc signs them:

    docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -T auth-svc \
        python - < load/seed.py > <somewhere outside git>/seed.json

The shapes of the documents are copied from the users and the tutorial that
stack-smoke-test.sh creates, so run that first (KEEP_STACK=1). It refuses to run
where those smoke users don't exist, which keeps it off production.
"""

import json
import os
import random
import sys
from datetime import UTC, datetime, timedelta

import jwt
from bson import ObjectId
from pymongo import MongoClient

from techlearn_common.auth import key_id, load_private_key

N_TUTORIALS = int(os.environ.get("LOAD_TUTORIALS", "10000"))
N_AUTHORS = int(os.environ.get("LOAD_AUTHORS", "20"))
N_STUDENTS = int(os.environ.get("LOAD_STUDENTS", "200"))
N_PROGRESS = int(os.environ.get("LOAD_PROGRESS", "20000"))
TOKEN_HOURS = int(os.environ.get("LOAD_TOKEN_HOURS", "4"))
BROKER_URL = os.environ.get("LOAD_BROKER_URL", "mqtt://loadbroker:1883")
BATCH = 500
SIGNING_KEY = load_private_key(os.environ["TOKEN_SIGNING_KEY"])

random.seed(20261217)  # the same library every run

# Common words appear in many tutorials, rare ones in about 1% (search.js asks for both).
COMMON = (
    "sensor voltage current resistor capacitor circuit microcontroller firmware "
    "temperature humidity pressure signal analog digital interrupt timer clock "
    "motor servo stepper driver battery power supply regulator converter amplifier "
    "filter frequency spectrum sampling protocol serial bus network wireless antenna "
    "gateway broker message topic payload telemetry dashboard alarm threshold "
    "calibration accuracy precision noise ground shield cable connector board layout "
    "solder component datasheet register memory flash bootloader debugger oscilloscope "
    "multimeter logic analyzer encoder decoder controller feedback loop tuning "
    "simulation model test measurement data logging storage cloud device module"
).split()
RARE = (
    "thermistor piezo hall-effect strain-gauge photodiode varistor optocoupler "
    "mosfet igbt triac zener schottky ferrite toroid balun duplexer diplexer "
    "lora zigbee modbus canbus profinet ethercat hart bacnet opcua dnp3 "
    "kalman fourier laplace nyquist bode nichols routh hurwitz ziegler smith "
    "watchdog brownout jtag swd fpga cpld asic dma uart spi i2c pwm adc dac"
).split()
CATEGORIES = ["electronics", "iot", "embedded", "control", "networking", "power"]
DIFFICULTIES = ["beginner", "intermediate", "advanced"]


def sentence(n=14):
    words = [random.choice(COMMON) for _ in range(n)]
    if random.random() < 0.08:
        words[random.randrange(n)] = random.choice(RARE)
    return " ".join(words).capitalize() + "."


def page_tree(title):
    """About 25 heading and paragraph blocks: 10 to 14 KB, like a real tutorial's text."""
    layout, y = [], 0
    for section in range(6):
        blocks = [
            ("heading", {"text": f"{section + 1}. {sentence(4)[:-1]}", "level": 2})
        ]
        blocks += [
            ("paragraph", {"text": " ".join(sentence() for _ in range(5))})
            for _ in range(3)
        ]
        for kind, props in blocks:
            layout.append(
                {
                    "id": f"b{len(layout)}",
                    "type": kind,
                    "grid": {
                        "x": 0,
                        "y": y,
                        "w": 12,
                        "h": 2 if kind == "heading" else 4,
                    },
                    "display_order": len(layout),
                    "visible": True,
                    "style": None,
                    "props": props,
                    "children": [],
                }
            )
            y += 2 if kind == "heading" else 4
    return {"schema_version": "1.0", "layout": layout, "title": title}


def search_text(tree):
    return " ".join(b["props"]["text"] for b in tree["layout"])


def token(user_id, role, now):
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(hours=TOKEN_HOURS),
    }
    return jwt.encode(
        payload, SIGNING_KEY, algorithm="EdDSA", headers={"kid": key_id(SIGNING_KEY)}
    )


def main():
    client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000)
    db = client[os.environ.get("MONGO_DB_NAME", "techlearn")]

    smoke_author = db.users.find_one({"email": "smoke-author@example.com"})
    smoke_student = db.users.find_one({"email": "smoke-student@example.com"})
    if not smoke_author or not smoke_student:
        sys.exit(
            "No smoke users here: run stack-smoke-test.sh with KEEP_STACK=1 first. "
            "This seed is only for that throwaway stack."
        )
    template_t = db.tutorials.find_one(
        {"status": "published", "published_version_id": {"$ne": None}}
    )
    if not template_t:
        sys.exit("No published tutorial to copy: the stack smoke test publishes one.")
    template_v = db.versions.find_one({"_id": template_t["published_version_id"]})

    now = datetime.now(UTC)
    run = now.strftime("%H%M%S")

    def user(role, i):
        doc = dict(smoke_author if role == "author" else smoke_student)
        doc.update(
            {
                "_id": ObjectId(),
                "username": f"load_{role}_{run}_{i}",
                "email": f"load-{role}-{run}-{i}@example.com",
                "full_name": f"Load {role.title()} {i}",
                "created_at": now,
                "updated_at": now,
            }
        )
        return doc

    authors = [user("author", i) for i in range(N_AUTHORS)]
    students = [user("student", i) for i in range(N_STUDENTS)]
    db.users.insert_many(authors + students, ordered=False)
    print(f"users: {len(authors)} authors, {len(students)} students", file=sys.stderr)

    # Published library (CAP-2).
    slugs, ids = [], []
    for start in range(0, N_TUTORIALS, BATCH):
        tutorials, versions = [], []
        for i in range(start, min(start + BATCH, N_TUTORIALS)):
            tid, vid = ObjectId(), ObjectId()
            title = sentence(5)[:-1]
            tree = page_tree(title)
            author = authors[i % len(authors)]
            published_at = now - timedelta(minutes=i)
            t = {k: v for k, v in template_t.items() if k not in ("_id", "workflow")}
            t.update(
                {
                    "_id": tid,
                    "slug": f"load-{run}-{i}",
                    "title": title,
                    "subtitle": sentence(8),
                    "description": " ".join(sentence() for _ in range(2)),
                    "tags": random.sample(COMMON, 3)
                    + ([random.choice(RARE)] if random.random() < 0.1 else []),
                    "category": random.choice(CATEGORIES),
                    "status": "published",
                    "author_id": author["_id"],
                    "published_version_id": vid,
                    "published_at": published_at,
                    "created_at": published_at,
                    "updated_at": published_at,
                    "search_text": search_text(tree),
                }
            )
            t.setdefault("metadata", {})
            t["metadata"] = {
                **(t["metadata"] or {}),
                "difficulty": random.choice(DIFFICULTIES),
            }
            v = {k: val for k, val in template_v.items() if k != "_id"}
            v.update(
                {
                    "_id": vid,
                    "tutorial_id": tid,
                    "page_tree": tree,
                    "version_number": 1,
                    "created_by": author["_id"],
                    "created_at": published_at,
                }
            )
            tutorials.append(t)
            versions.append(v)
            slugs.append(t["slug"])
            ids.append(str(tid))
        db.tutorials.insert_many(tutorials, ordered=False)
        db.versions.insert_many(versions, ordered=False)
        print(f"tutorials: {start + len(tutorials)}", file=sys.stderr)

    # One draft per author for page-tree saves (write.js).
    drafts = []
    for i, author in enumerate(authors):
        tid, vid = ObjectId(), ObjectId()
        tree = page_tree(f"Draft {i}")
        t = {
            k: v
            for k, v in template_t.items()
            if k not in ("_id", "workflow", "published_version_id")
        }
        t.update(
            {
                "_id": tid,
                "slug": f"load-draft-{run}-{i}",
                "title": f"Draft {i}",
                "status": "draft",
                "author_id": author["_id"],
                "published_at": None,
                "created_at": now,
                "updated_at": now,
                "search_text": "",
            }
        )
        v = {k: val for k, val in template_v.items() if k != "_id"}
        v.update(
            {
                "_id": vid,
                "tutorial_id": tid,
                "page_tree": tree,
                "version_number": 1,
                "created_by": author["_id"],
                "created_at": now,
            }
        )
        db.tutorials.insert_one(t)
        db.versions.insert_one(v)
        drafts.append(
            {
                "tutorial_id": str(tid),
                "token": token(author["_id"], "author", now),
                "page_tree": tree,
            }
        )

    # Past readers, for /tutorials/public/stats.
    progress, pairs = [], set()
    while len(progress) < N_PROGRESS:
        uid, tidx = random.randrange(N_PROGRESS // 10), random.randrange(N_TUTORIALS)
        if (uid, tidx) in pairs:
            continue
        pairs.add((uid, tidx))
        seen = now - timedelta(minutes=random.randrange(60 * 24 * 30))
        progress.append(
            {
                "user_id": ObjectId(f"{uid:024x}"),
                "tutorial_id": ObjectId(ids[tidx]),
                "read_percentage": float(random.randrange(101)),
                "time_spent_seconds": random.randrange(30, 3600),
                "last_accessed": seen,
                "started_at": seen,
                "completed": False,
                "quiz_results": [],
            }
        )
    for start in range(0, len(progress), 5000):
        db.progress.insert_many(progress[start : start + 5000], ordered=False)
    print(f"progress: {len(progress)}", file=sys.stderr)

    # The test broker (load/README.md starts it as the container "loadbroker").
    broker = db.mqtt_brokers.find_one({"url": BROKER_URL})
    broker_id = (
        broker["_id"]
        if broker
        else db.mqtt_brokers.insert_one(
            {
                "name": "Load-test broker",
                "type": "external",
                "url": BROKER_URL,
                "username": None,
                "password_encrypted": None,
                "qos_default": 0,
                "reconnect_delay_ms": 1000,
                "bridge_enabled": False,
                "active": True,
                "created_by": None,
                "created_at": now,
            }
        ).inserted_id
    )

    json.dump(
        {
            "run": run,
            "created_at": now.isoformat(),
            "slugs": slugs,
            "tutorial_ids": ids,
            "drafts": drafts,
            "students": [token(s["_id"], "student", now) for s in students],
            "broker_id": str(broker_id),
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main()
