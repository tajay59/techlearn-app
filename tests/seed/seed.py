#!/usr/bin/env python3
"""Load the test data (Test Strategy section 7.2) into a running stack: for the
browser tests in e2e/ and for the manual pass before a release.

    python3 tests/seed/seed.py [base-url]        # default http://localhost

The stack must have the test layer, docker-compose.test.yml (its broker is
registered here). Run from the repository, with the variables that tell Compose
which stack it is (COMPOSE_PROJECT_NAME, COMPOSE_FILE) if it isn't the default.

Never for production: the passwords are in this public repository. Standard
library only.

The users go straight into the database (scripts/ci/seed_smoke_users.py).
Everything else goes through the API, in the steps a person would take, so the
data is what the product itself would have stored. Run again, it adds what is
missing and leaves the rest alone.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import random
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from pages import (
    OLDER_PAGES,
    every_block,
    live_page,
    long_page,
    older_page,
    short_page,
)

ROOT = Path(__file__).resolve().parents[2]
FILES = Path(__file__).resolve().parent / "files"
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost").rstrip("/")
API = f"{BASE}/api/v1"
PASSWORD = "smoke-Passw0rd!"
TOTP_SECRET = b"12345678901234567890"  # gitleaks:allow (throwaway stack only)
INVITED = "smoke-invited@example.com"
# The limits per address stay on. This run counts as one client of its own
# (198.18.0.0/15 is set aside for tests, RFC 2544), so that signing in here
# doesn't use up the sign-ins of whatever ran just before.
CLIENT = f"198.18.{random.randrange(256)}.{random.randrange(1, 255)}"

BROKER = {
    "name": "Seed test broker",
    "url": "mqtt://test-broker:1883",
    "username": "techlearn-test",
    "password": "test-broker-only",
    "active": True,
}
TOPIC = "techlearn/seed/temperature"

TRACKS = [
    {
        "name": "Seed electronics",
        "slug": "seed-electronics",
        "color": "#3448c5",
        "description": "Circuits and parts, for the tests",
        "order": 90,
    },
    {
        "name": "Seed networking",
        "slug": "seed-networking",
        "color": "#0f766e",
        "description": "Sensors that send readings, for the tests",
        "order": 91,
    },
]

PRODUCTS = [
    {
        "sku": "SEED-RES-220",
        "category": "tools",
        "name": "Seed resistor pack",
        "description": "Ten 220 ohm resistors.",
        "price": 4.5,
        "stock": "in_stock",
        "stock_count": 40,
        "tutorial_paths": ["seed-published-tutorial"],
    },
    {
        "sku": "SEED-SENSOR-1",
        "category": "sensors",
        "name": "Seed temperature sensor",
        "description": "A sensor with a digital output.",
        "price": 12,
        "stock": "low",
        "stock_count": 3,
    },
    {
        "sku": "SEED-BOARD-1",
        "category": "mcu",
        "name": "Seed controller board",
        "description": "Out of stock until the next delivery.",
        "price": 30,
        "stock": "backorder",
        "stock_count": 0,
    },
]


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def call(
    method: str,
    path: str,
    token: str | None = None,
    body=None,
    *,
    form: dict | None = None,
    raw: tuple[bytes, str] | None = None,
    accept: tuple[int, ...] = (200, 201, 202, 204),
):
    headers = {"Accept": "application/json", "X-Forwarded-For": CLIENT}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
    elif raw is not None:
        data, headers["Content-Type"] = raw
    req = urllib.request.Request(
        f"{API}{path}", data=data, method=method, headers=headers
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status, text = resp.status, resp.read().decode()
    except urllib.error.HTTPError as err:
        status, text = err.code, err.read().decode("utf-8", "replace")
    except urllib.error.URLError as err:
        fail(f"{BASE} can't be reached: {err.reason}")
    if status not in accept:
        fail(f"{method} {path}: got {status}. {text[:400]}")
    return json.loads(text) if text else None


def every(path: str, token: str) -> list[dict]:
    """A whole list, page by page."""
    found, page, pages = [], 1, 1
    while page <= pages:
        sign = "&" if "?" in path else "?"
        answer = call("GET", f"{path}{sign}page={page}&per_page=100", token)
        found += answer["data"]
        page, pages = page + 1, answer["meta"]["pages"]
    return found


def totp(secret: bytes) -> str:
    """The authenticator app's code for now (RFC 6238)."""
    counter = struct.pack(">Q", int(time.time()) // 30)
    digest = hmac.new(secret, counter, hashlib.sha1).digest()
    at = digest[-1] & 15
    number = struct.unpack(">I", digest[at : at + 4])[0] & 0x7FFFFFFF
    return f"{number % 1_000_000:06d}"


def seed_users() -> None:
    script = (ROOT / "scripts/ci/seed_smoke_users.py").read_bytes()
    done = subprocess.run(
        ["docker", "compose", "exec", "-T", "auth-svc", "python", "-"],
        input=script,
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if done.returncode:
        fail(f"seeding the users: {done.stderr.decode('utf-8', 'replace')[-600:]}")


def sign_in(name: str) -> str:
    answer = call(
        "POST",
        "/auth/login",
        form={"username": f"smoke-{name}@example.com", "password": PASSWORD},
    )
    if "challenge" in answer:
        answer = call(
            "POST",
            "/auth/login/code",
            body={"challenge": answer["challenge"], "code": totp(TOTP_SECRET)},
        )
    return answer["access_token"]


def seed_invited_user(admin: str) -> None:
    if not any(u["email"] == INVITED for u in every("/users", admin)):
        call(
            "POST",
            "/users/invite",
            admin,
            {"email": INVITED, "full_name": "Smoke Invited", "role": "author"},
        )


def seed_tracks(editor: str) -> None:
    have = {t["slug"] for t in call("GET", "/tracks")}
    for track in TRACKS:
        if track["slug"] not in have:
            call("POST", "/tracks", editor, track, accept=(201, 409))


def upload(author: str, name: str) -> str:
    """The ID of the author's own copy of a seed file; uploaded once."""
    mine = call("GET", "/assets?per_page=100&sort=oldest", author)["data"]
    for asset in mine:
        if asset["original_name"] == name:
            return asset["id"]
    boundary = uuid.uuid4().hex
    content = (
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
        ).encode()
        + (FILES / name).read_bytes()
        + f"\r\n--{boundary}--\r\n".encode()
    )
    kind = f"multipart/form-data; boundary={boundary}"
    return call("POST", "/assets", author, raw=(content, kind))["asset_id"]


def wait_for_video(author: str, asset_id: str) -> None:
    for _ in range(90):
        asset = call("GET", f"/assets/{asset_id}/status", author)
        if asset["transcode_status"] == "ready":
            return
        if asset["transcode_status"] == "failed":
            fail(f"the seed video wasn't converted: {asset['error_message']}")
        time.sleep(2)
    fail("the seed video was still being converted after 3 minutes")


def seed_broker(admin: str) -> str:
    for broker in every("/mqtt/brokers", admin):
        if broker["name"] == BROKER["name"]:
            return broker["id"]
    return call("POST", "/mqtt/brokers", admin, BROKER)["id"]


# The way from a draft to each status: the step that leads to it, and who may
# take it (ROLE_PERMISSIONS in tutorial-svc's routers/publishing.py).
STATUSES = ["draft", "in_review", "approved", "published", "archived"]
STEP_TO = {
    "in_review": ("author", "submit"),
    "approved": ("editor", "approve"),
    "published": ("admin", "publish"),
    "archived": ("admin", "archive"),
}


def seed_tutorial(
    tokens: dict[str, str],
    have: dict[str, dict],
    title: str,
    tree: dict,
    *,
    status: str = "published",
    track: str = "Seed electronics",
    difficulty: str = "beginner",
) -> None:
    author = tokens["author"]
    reached = 0  # how far along STATUSES it is
    if found := have.get(title):
        reached = STATUSES.index(found["status"])
        if reached >= STATUSES.index(status):
            return
        tutorial_id = found["id"]  # an earlier run stopped half way
    else:
        tutorial_id = call(
            "POST",
            "/tutorials",
            author,
            {
                "title": title,
                "subtitle": "Made by the seed",
                "description": f"{title}: test data, made by the seed.",
                "category": track,
                "tags": ["seed"],
                "metadata": {"difficulty": difficulty, "read_time_minutes": 5},
            },
        )["id"]
    path = f"/tutorials/{tutorial_id}"
    if reached == 0:
        call("POST", f"{path}/lock/acquire", author)
        call("PUT", f"{path}/page-tree", author, {**tree, "_save_type": "manual"})
        call("DELETE", f"{path}/lock/release", author)
    for step in STATUSES[reached + 1 : STATUSES.index(status) + 1]:
        who, action = STEP_TO[step]
        call("POST", f"{path}/{action}", tokens[who])
    print(f"made  {title} ({status})")


def seed_tutorials(tokens: dict[str, str], media: dict[str, str], broker: str) -> None:
    # Oldest first, so that of two with one title the seed's own is kept.
    have: dict[str, dict] = {}
    for status in STATUSES:
        for t in reversed(every(f"/tutorials?status={status}", tokens["editor"])):
            if t["title"].startswith("Seed "):
                have.setdefault(t["title"], t)

    # Enough published ones in Seed electronics, where the rest go, to fill more
    # than one page of a track on Learn (12 a page). The named ones come last, so
    # the newest-first lists start with them.
    for n in range(1, 4):
        title = f"Seed exercise {n}"
        seed_tutorial(tokens, have, title, short_page(title))
    for n in range(1, 6):
        title = f"Seed lesson {n}"
        seed_tutorial(tokens, have, title, short_page(title), track="Seed networking")
    for version in OLDER_PAGES:
        seed_tutorial(
            tokens, have, f"Seed page of version {version}", older_page(version)
        )
    for status in STATUSES:
        title = f"Seed {status.replace('_', '-')} tutorial"
        tree = long_page(title) if status == "published" else short_page(title)
        seed_tutorial(tokens, have, title, tree, status=status)
    seed_tutorial(tokens, have, "Seed live data", live_page(broker, TOPIC))
    page = every_block(
        picture=media["resistor.png"],
        clip=media["clip.mp4"],
        pdf=media["datasheet.pdf"],
        broker=broker,
        topic=TOPIC,
    )
    seed_tutorial(tokens, have, "Seed every block", page, difficulty="advanced")


def seed_products(admin: str) -> None:
    for product in PRODUCTS:
        call("POST", "/shop/products", admin, product, accept=(201, 409))


def seed_banners(admin: str, picture: str) -> None:
    """Five slides, as the settings service wants. The home page leaves out a
    slide whose tutorial or part isn't there, and these all are."""
    lessons = [
        ("seed-every-block", "Every block on one page"),
        ("seed-published-tutorial", "Start with one resistor"),
        ("seed-lesson-1", "Send your first reading"),
    ]
    slides = [
        {
            "id": f"seed-{n}",
            "kind": "tutorial",
            "eyebrow": "Tutorial",
            "tag": slug,
            "title": title,
            "desc": "Test data, made by the seed.",
            "href": f"/tutorial/{slug}",
            "media_url": f"/media/{picture}",
            "media_type": "image",
        }
        for n, (slug, title) in enumerate(lessons, 1)
    ] + [
        {
            "id": f"seed-{n}",
            "kind": "product",
            "eyebrow": "Shop",
            "tag": product["sku"],
            "title": product["name"],
            "desc": product["description"],
            "href": f"/shop?sku={product['sku']}",
        }
        for n, product in enumerate(PRODUCTS[:2], 4)
    ]
    call("PUT", "/settings/banners", admin, slides)


def main() -> None:
    seed_users()
    tokens = {name: sign_in(name) for name in ("admin", "editor", "author")}
    seed_invited_user(tokens["admin"])
    seed_tracks(tokens["editor"])
    call("GET", "/settings/theme")  # every stack starts with a theme
    media = {
        name: upload(tokens["author"], name)
        for name in ("resistor.png", "clip.mp4", "datasheet.pdf")
    }
    wait_for_video(tokens["author"], media["clip.mp4"])
    broker = seed_broker(tokens["admin"])
    seed_tutorials(tokens, media, broker)
    seed_products(tokens["admin"])
    seed_banners(tokens["admin"], media["resistor.png"])
    print(f"The seed is in {BASE}")


if __name__ == "__main__":
    main()
