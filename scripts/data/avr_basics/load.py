"""Load the AVR Basics tutorials into a TechLearn site through its API.

    python load.py --base http://localhost --email you@example.com            # check only
    python load.py --base http://localhost --email you@example.com --apply    # make the changes

Signs in (password from TECHLEARN_PASSWORD, or asked for), uploads the figures
to asset-svc, creates each tutorial as a draft (or updates the draft it made
before) and saves its page tree as a new manual version. It never submits,
approves or publishes anything: the series waits for Series (PRD 6.5).

--create-track also adds the Microcontrollers track (admins only). Leave it
off on production until the tutorials are published: a track lists only
published tutorials, so an empty one promises what readers can't open yet.

What it made is remembered in state-<host>.json next to this file, so a
second run updates the same tutorials instead of making new ones.
"""

from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import importlib  # noqa: E402

# t1_….py to t7_….py, in order; the series is written one tutorial at a time.
MODULES = [importlib.import_module(f.stem) for f in sorted(HERE.glob("t[0-9]_*.py"))]
TRACK = {
    "name": "Microcontrollers",
    "slug": "microcontrollers",
    "color": "#133250",
    "order": 7,
    "description": "Programming small chips in C: ports, timing, inputs and displays, on the AVR ATtiny2313.",
}
BLOCK_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class Api:
    def __init__(self, base: str):
        self.base = base.rstrip("/") + "/api/v1"
        self.token = ""

    def exists(self, path: str) -> bool:
        """False when the site answers 404; any other error stops the run."""
        req = urllib.request.Request(
            self.base + path, headers={"Authorization": f"Bearer {self.token}"}
        )
        try:
            with urllib.request.urlopen(req, timeout=60):
                return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            raise SystemExit(f"GET {path}: HTTP {e.code}") from e

    def call(self, method: str, path: str, body=None, form=None, files=None):
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = None
        if files:
            boundary = uuid.uuid4().hex
            name, content, mime = files
            data = (
                (
                    f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                    f"Content-Type: {mime}\r\n\r\n"
                ).encode()
                + content
                + f"\r\n--{boundary}--\r\n".encode()
            )
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif form is not None:
            data = urllib.parse.urlencode(form).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            self.base + path, data=data, method=method, headers=headers
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raise SystemExit(
                f"{method} {path}: HTTP {e.code} {e.read().decode(errors='replace')[:500]}"
            ) from e


def build_all() -> list[tuple[dict, dict]]:
    out = []
    for m in MODULES:
        tree = m.build().tree()
        check(m.META["key"], tree)
        out.append((m.META, tree))
    return out


def check(key: str, tree: dict) -> None:
    """The checks the server would refuse with, so a dry run finds them first."""
    seen = set()

    def walk(blocks):
        for b in blocks:
            assert BLOCK_ID.match(b["id"]), f"{key}: bad block id {b['id']}"
            assert b["id"] not in seen, f"{key}: duplicate block id {b['id']}"
            seen.add(b["id"])
            for name in b["props"]:
                assert re.match(
                    r"^[A-Za-z_][A-Za-z0-9_]*$", name
                ) and not name.lower().startswith("on"), f"{key}: prop {name}"
            walk(b["children"])

    walk(tree["layout"])


def images_in(tree: dict) -> set[str]:
    found = set()

    def walk(blocks):
        for b in blocks:
            a = b["props"].get("asset_id")
            if isinstance(a, str) and a.startswith("@"):
                found.add(a[1:])
            walk(b["children"])

    walk(tree["layout"])
    return found


def fill(tree: dict, assets: dict[str, str], slugs: dict[str, str]) -> dict:
    text = json.dumps(tree)
    for file, asset_id in assets.items():
        text = text.replace(json.dumps("@@" + file), json.dumps(f"/media/{asset_id}"))
        text = text.replace(json.dumps("@" + file), json.dumps(asset_id))
    for key, slug in slugs.items():
        text = text.replace("{{" + key + "}}", f"/tutorial/{slug}")
    tree = json.loads(text)

    # A link to a tutorial not written yet becomes plain emphasis, with a warning.
    def unlink(blocks):
        for b in blocks:
            for k, v in b["props"].items():
                if isinstance(v, str) and "{{t" in v:
                    print(f"  warning: {b['id']} links to a tutorial not written yet")
                    b["props"][k] = re.sub(r"\[([^\]]+)\]\(\{\{t\d\}\}\)", r"*\1*", v)
            unlink(b["children"])

    unlink(tree["layout"])
    return tree


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", required=True, help="site address, e.g. http://localhost")
    ap.add_argument(
        "--email", required=True, help="an author's, editor's or admin's sign-in e-mail"
    )
    ap.add_argument(
        "--apply", action="store_true", help="make the changes (default: check only)"
    )
    ap.add_argument(
        "--create-track",
        action="store_true",
        help="add the Microcontrollers track if missing (admin)",
    )
    ap.add_argument(
        "--only",
        default="",
        help="comma-separated keys to save, e.g. t4 (links still resolve)",
    )
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    built = build_all()
    only = {k for k in args.only.split(",") if k}
    for meta, tree in built:
        n = sum(1 for _ in tree["layout"])
        print(
            f"  {meta['key']}  {meta['title']}  ({n} blocks, figures: {', '.join(sorted(images_in(tree))) or 'none'})"
        )
    if not args.apply:
        print("Checked. Nothing sent. Run again with --apply to load.")
        return 0

    host = urllib.parse.urlparse(args.base).netloc.replace(":", "_")
    state_path = HERE / f"state-{host}.json"
    state = (
        json.loads(state_path.read_text())
        if state_path.exists()
        else {"assets": {}, "tutorials": {}}
    )

    api = Api(args.base)
    password = os.environ.get("TECHLEARN_PASSWORD") or getpass.getpass(
        f"Password for {args.email}: "
    )
    api.token = api.call(
        "POST", "/auth/login", form={"username": args.email, "password": password}
    )["access_token"]

    tracks = {t["name"]: t for t in api.call("GET", "/tracks")}
    if TRACK["name"] not in tracks:
        if not args.create_track:
            raise SystemExit(
                "The Microcontrollers track doesn't exist. Run with --create-track (as an admin) on a "
                "site where it may appear now, or ask an admin to add it."
            )
        api.call("POST", "/tracks", body=TRACK)
        print("  added track Microcontrollers")

    # Figures: upload each once per site; again only if the file changed or
    # someone deleted it from the site.
    assets: dict[str, str] = {}
    for file in sorted(set().union(*(images_in(t) for _, t in built))):
        content = (HERE / "figures" / file).read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        known = state["assets"].get(file)
        if known and known["sha256"] == digest and api.exists(f"/assets/{known['id']}"):
            assets[file] = known["id"]
            continue
        r = api.call("POST", "/assets", files=(file, content, "image/png"))
        assets[file] = r["asset_id"]
        state["assets"][file] = {"id": r["asset_id"], "sha256": digest}
        print(f"  uploaded {file} -> {r['asset_id']}")
        state_path.write_text(json.dumps(state, indent=2))

    # Tutorials: create every one first, so links between them resolve.
    slugs: dict[str, str] = {}
    for meta, _ in built:
        details = {
            "title": meta["title"],
            "subtitle": meta["subtitle"],
            "description": meta["description"],
            "category": meta["category"],
            "tags": meta["tags"],
            "metadata": {
                "difficulty": meta["difficulty"],
                "read_time_minutes": meta["minutes"],
            },
        }
        known = state["tutorials"].get(meta["key"])
        if known:
            t = api.call("GET", f"/tutorials/{known}")
            if t["status"] == "draft":
                t = api.call("PUT", f"/tutorials/{known}", body=details)
        else:
            t = api.call("POST", "/tutorials", body=details)
            state["tutorials"][meta["key"]] = t["id"]
            state_path.write_text(json.dumps(state, indent=2))
            print(f"  created  {meta['key']}  /tutorial/{t['slug']}")
        slugs[meta["key"]] = t["slug"]

    for meta, tree in built:
        if only and meta["key"] not in only:
            continue
        tid = state["tutorials"][meta["key"]]
        body = fill(tree, assets, slugs)
        body["_save_type"] = "manual"
        body["_label"] = "AVR Basics loader"
        api.call("POST", f"/tutorials/{tid}/lock/acquire")
        try:
            api.call("PUT", f"/tutorials/{tid}/page-tree", body=body)
        finally:
            api.call("DELETE", f"/tutorials/{tid}/lock/release")
        print(
            f"  saved    {meta['key']}  /tutorial/{slugs[meta['key']]}  (builder: /builder/{tid})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
