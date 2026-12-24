#!/usr/bin/env python3
"""End-to-end checks of access rules and the review workflow, through nginx
and Kong, against a stack that stack-smoke-test.sh booted.

    python3 scripts/ci/workflow_check.py [base-url]     # default http://localhost

Needs the users from seed_smoke_users.py. Standard library only.

What it proves:
- every API prefix the SPA uses is routed by Kong (TAD RISK-1, RISK-2, RISK-18)
- a refresh token is refused as a Bearer token (RISK-8)
- an admin's or editor's password alone gives no session: a code must follow, and
  someone who has no authenticator app yet must set one up first (ADR-0031)
- readers can't take the lock, read a draft, save or upload (RISK-3, 4, 27)
- the reviewed version is what gets published, not a later save, and search
  indexes only the published version (ADR-0009, RISK-5, RISK-6)
- push-live publishes exactly the version named
- each step is in the audit log with who did it, for admins only (PRD PUB-7)
- a series page reaches readers only once approved and published, lists an
  unpublished part as "coming soon", and is found by search (PRD SER-1 to SER-10)
- deleting one of two identical uploads for good keeps the files the other
  still uses (DATA-1)
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost").rstrip("/")
API = f"{BASE}/api/v1"
PASSWORD = "smoke-Passw0rd!"
TOTP_SECRET = b"12345678901234567890"  # gitleaks:allow (smoke-test stack only)
KONG_NO_ROUTE = "no Route matched"


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    sys.exit(1)


def ok(msg: str) -> None:
    print(f"ok   {msg}")


def call(
    method: str,
    path: str,
    token: str | None = None,
    body=None,
    form: dict | None = None,
    raw: bytes | None = None,
    content_type: str | None = None,
):
    url = path if path.startswith("http") else f"{API}{path}"
    headers = {"Accept": "application/json"}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif raw is not None:
        data = raw
        headers["Content-Type"] = content_type or "application/octet-stream"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            text = resp.read().decode("utf-8", "replace")
            return resp.status, text, resp.headers
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8", "replace"), err.headers


def expect(status: int, wanted, what: str, text: str = "") -> None:
    wanted = wanted if isinstance(wanted, (tuple, list, set)) else (wanted,)
    if status not in wanted:
        fail(f"{what}: got {status}, wanted {'/'.join(map(str, wanted))}. {text[:300]}")


def expect_problem(status: int, text: str, headers, wanted: int, kind: str, what: str):
    """The answer is an RFC 9457 problem of this kind (docs/api/README.md, 5.2)."""
    expect(status, wanted, what, text)
    media = (headers.get("Content-Type") or "").split(";")[0]
    problem = as_json(text) if media == "application/problem+json" else {}
    if problem.get("type", "").rsplit("/")[-1] != kind or problem["status"] != wanted:
        fail(f"{what}: not a {kind} problem ({media}): {text[:300]}")


def as_json(text: str):
    try:
        return json.loads(text)
    except ValueError:
        fail(f"not JSON: {text[:200]}")


def totp(secret: bytes) -> str:
    """The authenticator app's code for now (RFC 6238)."""
    digest = hmac.new(
        secret, struct.pack(">Q", int(time.time()) // 30), hashlib.sha1
    ).digest()
    at = digest[-1] & 15
    return (
        f"{(struct.unpack('>I', digest[at : at + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"
    )


def password_step(name: str) -> tuple[str, object]:
    status, text, headers = call(
        "POST",
        "/auth/login",
        form={
            "username": f"smoke-{name}@example.com",
            "password": PASSWORD,
        },
    )
    expect(status, 200, f"login as {name}", text)
    return text, headers


def second_step(name: str, wanted: str) -> dict:
    """The answer to the password of someone who needs a second step: no session."""
    text, headers = password_step(name)
    step = as_json(text)
    if (
        step.get("second_step") != wanted
        or "access_token" in step
        or headers.get_all("Set-Cookie")
    ):
        fail(f"the password alone must not sign {name} in: {text[:300]}")
    return step


def login(role: str) -> tuple[str, str]:
    if role in ("admin", "editor"):
        challenge = second_step(role, "code")["challenge"]
        status, text, headers = call(
            "POST",
            "/auth/login/code",
            body={"challenge": challenge, "code": totp(TOTP_SECRET)},
        )
        expect(status, 200, f"code of {role}", text)
    else:
        text, headers = password_step(role)
    refresh = ""
    for cookie in headers.get_all("Set-Cookie") or []:
        if cookie.startswith("refresh_token="):
            refresh = cookie.split(";", 1)[0].split("=", 1)[1]
    return as_json(text)["access_token"], refresh


def page_tree(word: str) -> dict:
    return {
        "schema_version": "1.0",
        "layout": [
            {
                "id": "b1",
                "type": "paragraph",
                "display_order": 0,
                "visible": True,
                "grid": {"x": 0, "y": 0, "w": 12, "h": 2},
                "props": {"text": f"Smoke test paragraph {word}"},
                "children": [],
            }
        ],
    }


def wait_for(what: str, check, timeout: float = 90.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(2)
    fail(f"timed out after {timeout:.0f}s waiting for {what}")


def search_hits(word: str) -> list[str]:
    status, text, _ = call("GET", f"/search?q={word}")
    if status != 200:
        return []
    return [r.get("slug") for r in as_json(text).get("data", [])]


# --- Kong routes ------------------------------------------------------------
for path in ("/tracks", "/health", "/tutorials/published", "/settings/theme"):
    status, text, _ = call("GET", path)
    expect(status, 200, f"GET {path}", text)
ok("Kong routes /tracks, /health, /tutorials/published and /settings/theme (200)")

for method, path in (
    ("PATCH", "/assets/00000000-0000-0000-0000-000000000000"),
    ("POST", "/notifications/ws-ticket"),
    ("GET", "/audit-log"),
):
    status, text, _ = call(method, path, body=None if method == "GET" else {})
    if KONG_NO_ROUTE in text or status == 405:
        fail(f"{method} {path} is not routed by Kong ({status}: {text[:120]})")
    expect(status, 401, f"{method} {path} without a token", text)
ok(
    "Kong routes PATCH /assets/{id}, POST /notifications/ws-ticket and GET /audit-log"
    " (401 without a token)"
)

# --- sign in ----------------------------------------------------------------
tokens: dict[str, str] = {}
refresh_cookie = ""
for role in ("admin", "editor", "author", "student"):
    tokens[role], refresh = login(role)
    refresh_cookie = refresh_cookie or refresh
ok("signed in as admin and editor (password, then code), author and student")

step = second_step("new-editor", "setup")
status, text, _ = call(
    "POST", "/auth/login/code", body={"challenge": step["challenge"], "code": "123456"}
)
expect(status, 401, "a setup challenge sent to the code step", text)
status, text, _ = call("GET", "/auth/me", token=step["challenge"])
expect(status, 401, "a challenge used as a Bearer token", text)
status, text, _ = call(
    "POST",
    "/auth/login/setup",
    body={
        "challenge": step["challenge"],
        "code": totp(base64.b32decode(step["secret"])),
    },
)
expect(status, 200, "an editor setting up the second factor", text)
if len(as_json(text).get("recovery_codes", [])) != 10:
    fail("setting up the second factor gave no recovery codes")
status, text, _ = call("GET", "/auth/me", token=as_json(text)["access_token"])
expect(status, 200, "the new editor's first request", text)
ok("an editor without a second factor gets a session only after setting one up")

if not refresh_cookie:
    fail("login set no refresh_token cookie")
status, text, _ = call("GET", "/notifications", token=refresh_cookie)
expect(status, 401, "refresh token used as a Bearer token", text)
ok("a refresh token is refused as a Bearer token")

status, text, _ = call("POST", "/notifications/ws-ticket", token=tokens["author"])
expect(status, 200, "POST /notifications/ws-ticket", text)
if not as_json(text).get("ticket"):
    fail("ws-ticket response has no ticket")
ok("WebSocket ticket issued")

# --- access rules -----------------------------------------------------------
status, text, _ = call(
    "POST", "/tutorials", token=tokens["student"], body={"title": "x"}
)
expect(status, 403, "student creating a tutorial", text)

run = secrets.token_hex(4)
status, text, _ = call(
    "POST",
    "/tutorials",
    token=tokens["author"],
    body={"title": f"Smoke tutorial {run}", "category": "IoT"},
)
expect(status, 201, "author creating a tutorial", text)
tutorial = as_json(text)
tid, slug = tutorial["id"], tutorial["slug"]
ok(f"author created tutorial {slug}")

# --- errors (docs/api/README.md, section 5.2): a service's own, and Kong's
status, text, headers = call("GET", "/tutorials/by-slug/no-such-tutorial")
expect_problem(status, text, headers, 404, "not-found", "a slug nobody has")
status, text, headers = call("GET", "/no-such-route")
expect_problem(status, text, headers, 404, "not-found", "a path Kong doesn't route")

# --- details (PRD BLD-1) ------------------------------------------------------
details = {
    "slug": f"smoke-address-{run}",
    "title": f"Smoke details {run}",
    "category": "security",
    "tags": [f"tag{run}"],
    "metadata": {"difficulty": "advanced"},
}
status, text, _ = call(
    "PUT", f"/tutorials/{tid}", token=tokens["student"], body=details
)
expect(status, 403, "student changing the details", text)
status, text, _ = call(
    "PUT",
    f"/tutorials/{tid}",
    token=tokens["author"],
    body={"category": "no such track"},
)
expect(status, 422, "a track that doesn't exist", text)
status, text, _ = call("PUT", f"/tutorials/{tid}", token=tokens["author"], body=details)
expect(status, 200, "author changing a draft's details", text)
changed = as_json(text)
if changed["slug"] != details["slug"] or changed["category"] != "Security":
    fail(f"the details were not saved: {text[:300]}")
slug = changed["slug"]
status, text, _ = call(
    "PATCH",
    f"/tutorials/{tid}/theme",
    token=tokens["author"],
    body={"heading_font": "Inter"},
)
expect(status, 200, "author changing a draft's fonts", text)
ok("the author can set a draft's fonts, address, track, tags and difficulty")

status, text, _ = call(
    "POST", f"/tutorials/{tid}/lock/acquire", token=tokens["student"]
)
expect(status, 403, "student taking the lock", text)
status, text, _ = call("GET", f"/tutorials/{tid}/page-tree", token=tokens["student"])
expect(status, 403, "student reading the draft", text)
status, text, _ = call(
    "PUT", f"/tutorials/{tid}/page-tree", token=tokens["student"], body=page_tree("x")
)
expect(status, 403, "student saving", text)

boundary = "smokeboundary"
upload = (
    f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="a.txt"\r\n'
    f"Content-Type: text/plain\r\n\r\nhello\r\n--{boundary}--\r\n"
).encode()
status, text, _ = call(
    "POST",
    "/assets",
    token=tokens["student"],
    raw=upload,
    content_type=f"multipart/form-data; boundary={boundary}",
)
expect(status, 403, "student uploading a file", text)
ok("a student can't take the lock, read a draft, save or upload")

# --- review workflow (ADR-0009) ---------------------------------------------
reviewed, unreviewed = f"reviewed{run}", f"unreviewed{run}"

status, text, _ = call("POST", f"/tutorials/{tid}/lock/acquire", token=tokens["author"])
expect(status, 200, "author taking the lock", text)
# A block id that would change the address it is put in (Security model TH-65).
bad_tree = page_tree(reviewed)
bad_tree["layout"][0]["id"] = f"../../../tutorials/{tid}/approve?x="
status, text, headers = call(
    "PUT", f"/tutorials/{tid}/page-tree", token=tokens["author"], body=bad_tree
)
expect_problem(
    status, text, headers, 422, "validation-failed", "a block id with ../ in it"
)
status, text, _ = call(
    "PUT",
    f"/tutorials/{tid}/page-tree",
    token=tokens["author"],
    body=page_tree(reviewed),
)
expect(status, 200, "author saving version 1", text)
v1 = as_json(text)["version_id"]

status, text, _ = call("POST", f"/tutorials/{tid}/submit", token=tokens["author"])
expect(status, 200, "author submitting for review", text)
if as_json(text).get("review_version_id") != v1:
    fail(
        f"submit pinned {as_json(text).get('review_version_id')}, not version 1 ({v1})"
    )

status, text, _ = call(
    "PUT", f"/tutorials/{tid}", token=tokens["author"], body={"title": "x"}
)
expect(status, 403, "author changing the details during review", text)
status, text, _ = call(
    "PATCH",
    f"/tutorials/{tid}/theme",
    token=tokens["author"],
    body={"heading_font": "Lora"},
)
expect(status, 403, "author changing the fonts during review", text)

status, text, _ = call(
    "PUT",
    f"/tutorials/{tid}/page-tree",
    token=tokens["author"],
    body=page_tree(unreviewed),
)
expect(status, 200, "author saving version 2 during review", text)
v2 = as_json(text)["version_id"]

status, text, _ = call("POST", f"/tutorials/{tid}/approve", token=tokens["author"])
expect(status, 403, "author approving their own tutorial", text)
status, text, _ = call("POST", f"/tutorials/{tid}/approve", token=tokens["editor"])
expect(status, 200, "editor approving", text)
if as_json(text).get("approved_version_id") != v1:
    fail("approve did not approve the version under review")

status, text, _ = call("POST", f"/tutorials/{tid}/publish", token=tokens["admin"])
expect(status, 200, "admin publishing", text)
if as_json(text).get("published_version_id") != v1:
    fail("publish did not publish the approved version")
ok("submit pins version 1; a later save doesn't change what is approved and published")

status, text, _ = call("GET", f"/tutorials/by-slug/{slug}/page-tree")
expect(status, 200, "reader loading the published page", text)
if reviewed not in text or unreviewed in text:
    fail("readers see unreviewed content")
ok("readers get the reviewed version")

wait_for("search to index the published version", lambda: slug in search_hits(reviewed))
if slug in search_hits(unreviewed):
    fail("search indexes text that was never published")
ok("search finds the published text, not the unreviewed save")

status, text, _ = call(
    "GET", f"/search?tags=tag{run}&difficulty=advanced&category=Security"
)
expect(status, 200, "searching by tag, difficulty and track", text)
if slug not in text:
    fail("search filters don't find the tutorial by its details")
status, text, _ = call(
    "PUT", f"/tutorials/{tid}", token=tokens["admin"], body={"slug": f"moved-{run}"}
)
expect(status, 409, "changing the address after publication", text)
status, text, _ = call(
    "PUT", f"/tutorials/{tid}", token=tokens["editor"], body={"title": f"Edited {run}"}
)
expect(status, 200, "editor changing a published tutorial's title", text)
status, text, _ = call(
    "PATCH",
    f"/tutorials/{tid}/theme",
    token=tokens["author"],
    body={"heading_font": "Lora"},
)
expect(status, 403, "author changing a published tutorial's fonts", text)
status, text, _ = call(
    "PATCH",
    f"/tutorials/{tid}/theme",
    token=tokens["editor"],
    body={"heading_font": "Roboto"},
)
expect(status, 200, "editor changing a published tutorial's fonts", text)
status, text, _ = call("GET", f"/tutorials/by-slug/{slug}")
if (as_json(text).get("theme") or {}).get("heading_font") != "Roboto":
    fail("readers don't get the fonts the editor set")
status, text, _ = call("GET", "/tutorials/published?per_page=100")
if f"Edited {run}" not in text:
    fail("the published list still has the old title")
ok(
    "readers can filter by the details; after publication only editors change them, and the address is fixed"
)

status, text, _ = call(
    "POST",
    f"/tutorials/{tid}/push-live",
    token=tokens["author"],
    body={"version_id": v2},
)
expect(status, 403, "author pushing live", text)
status, text, _ = call(
    "POST",
    f"/tutorials/{tid}/push-live",
    token=tokens["editor"],
    body={"version_id": v2},
)
expect(status, 200, "editor pushing version 2 live", text)
status, text, _ = call("GET", f"/tutorials/by-slug/{slug}/page-tree")
if unreviewed not in text:
    fail("push-live did not publish the version named")
wait_for("search to index the pushed version", lambda: slug in search_hits(unreviewed))
ok("push-live publishes exactly the version named, and search follows")

status, text, _ = call("GET", f"/audit-log?target_id={tid}", token=tokens["editor"])
expect(status, 403, "editor reading the audit log", text)
status, text, _ = call("GET", f"/audit-log?target_id={tid}", token=tokens["admin"])
expect(status, 200, "admin reading the audit log", text)
steps = [(e["action"], e["actor"]["role"]) for e in as_json(text)["data"]]
if steps != [
    ("tutorial.push_live", "editor"),
    ("tutorial.publish", "admin"),
    ("tutorial.approve", "editor"),
    ("tutorial.submit", "author"),
]:
    fail(f"the audit log doesn't show who did each step: {steps}")
ok("the audit log shows who did each step, to admins only (PUB-7)")

status, text, _ = call(
    "DELETE", f"/tutorials/{tid}/lock/release", token=tokens["author"]
)
expect(status, (200, 204), "author releasing the lock", text)

# --- series (PRD SER-1 to SER-10) ---------------------------------------------
status, text, _ = call(
    "POST",
    "/tutorials",
    token=tokens["author"],
    body={"title": f"Smoke part two {run}"},
)
expect(status, 201, "author creating a second tutorial", text)
part_two = as_json(text)["id"]
series_body = {
    "slug": f"smoke-series-{run}",
    "content": {
        "title": f"Smoke series {run}",
        "summary": f"seriesword{run}",
        "items": [{"tutorial_id": tid}, {"tutorial_id": part_two}],
    },
}
status, text, _ = call("POST", "/series", token=tokens["student"], body=series_body)
expect(status, 403, "student creating a series", text)
status, text, _ = call("POST", "/series", token=tokens["author"], body=series_body)
expect(
    status, 201, "author creating a series with a published tutorial and a draft", text
)
series = as_json(text)
sid = series["id"]
status, text, _ = call(
    "POST",
    "/series",
    token=tokens["author"],
    body={"content": {"title": "Second series", "items": [{"tutorial_id": part_two}]}},
)
expect(status, 409, "a tutorial in two series", text)
status, text, _ = call("GET", f"/series/by-slug/{series_body['slug']}")
expect(status, 404, "readers opening a series before it is approved", text)
status, text, _ = call("POST", f"/series/{sid}/submit", token=tokens["author"])
expect(status, 200, "author submitting the series", text)
status, text, _ = call("POST", f"/series/{sid}/approve", token=tokens["author"])
expect(status, 403, "author approving their own series", text)
status, text, _ = call("POST", f"/series/{sid}/approve", token=tokens["editor"])
expect(status, 200, "editor approving the series", text)
status, text, _ = call("POST", f"/series/{sid}/publish", token=tokens["admin"])
expect(status, 200, "admin publishing the series", text)
status, text, _ = call("GET", f"/series/by-slug/{series_body['slug']}")
expect(status, 200, "readers opening the series page", text)
parts = as_json(text)["parts"]
if [p["available"] for p in parts] != [True, False] or parts[1].get("slug"):
    fail(f"the draft part is not 'coming soon': {parts}")
status, text, _ = call("GET", f"/tutorials/{part_two}", token=tokens["author"])
if as_json(text).get("status") != "draft":
    fail("approving the series changed its tutorial's status")
status, text, _ = call("GET", f"/series/for-tutorial/{tid}")
expect(status, 200, "the series bar for a published part", text)
status, text, _ = call("GET", f"/series/for-tutorial/{part_two}")
expect(status, 404, "the series bar for an unpublished part", text)
status, text, _ = call("GET", f"/search?q=seriesword{run}")
expect(status, 200, "searching for the series", text)
if series_body["slug"] not in [s.get("slug") for s in as_json(text).get("series", [])]:
    fail(f"search doesn't list the series: {text[:300]}")
ok(
    "a series is reviewed before readers see it, shows unpublished parts as coming soon, and is found by search"
)

# --- duplicate uploads share files (DATA-1) -----------------------------------


def png(rgb: bytes) -> bytes:
    """A 1x1 PNG of one colour."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\x00" + rgb))
        + chunk(b"IEND", b"")
    )


def upload_png(data: bytes) -> dict:
    body = (
        b"--" + boundary.encode() + b'\r\nContent-Disposition: form-data; name="file"; '
        b'filename="dup.png"\r\nContent-Type: image/png\r\n\r\n'
        + data
        + b"\r\n--"
        + boundary.encode()
        + b"--\r\n"
    )
    status, text, _ = call(
        "POST",
        "/assets",
        token=tokens["admin"],
        raw=body,
        content_type=f"multipart/form-data; boundary={boundary}",
    )
    expect(status, 202, "admin uploading an image", text)
    return as_json(text)


image = png(secrets.token_bytes(3))  # new content each run, so only these two match
first, second = upload_png(image), upload_png(image)
if first.get("deduplicated") or not second.get("deduplicated"):
    fail(f"the second identical upload was not de-duplicated: {first} {second}")
for aid in (first["asset_id"], second["asset_id"]):
    status, text, _ = call("GET", f"{BASE}/media/{aid}")
    expect(status, 200, f"fetching uploaded image {aid}", text)

status, text, _ = call("DELETE", f"/assets/{first['asset_id']}", token=tokens["admin"])
expect(status, 204, "moving the first copy to the trash", text)
status, text, _ = call(
    "DELETE", f"/assets/{first['asset_id']}/permanent", token=tokens["admin"]
)
expect(status, 204, "deleting the first copy for good", text)
status, text, _ = call("GET", f"{BASE}/media/{second['asset_id']}")
expect(
    status, 200, "fetching the second copy after the first was deleted (DATA-1)", text
)

status, text, _ = call("DELETE", f"/assets/{second['asset_id']}", token=tokens["admin"])
expect(status, 204, "moving the second copy to the trash", text)
status, text, _ = call(
    "DELETE", f"/assets/{second['asset_id']}/permanent", token=tokens["admin"]
)
expect(status, 204, "deleting the second copy for good", text)
ok("deleting one of two identical uploads keeps the other's files")

print("\nworkflow checks passed")
