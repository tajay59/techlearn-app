"""Who may do what with files, route by route (docs/api/supplements/asset-svc.yaml)."""

import json
from datetime import UTC, datetime

import pytest
from bson import ObjectId
from samples import ASSETS, add_asset, picture

from techlearn_common.testing import mint_access_token

pytestmark = pytest.mark.asyncio

PEOPLE = ("signed out", "student", "another author", "the uploader", "editor", "admin")
ADMIN_ONLY = (401, 403, 403, 403, 403, 200)
EDITORS = (401, 403, 403, 403, 200, 200)
OWNER_OR_EDITOR = (401, 403, 403, 200, 200, 200)
SIGNED_IN = (401, 200, 200, 200, 200, 200)


def answering(statuses: tuple, success: int) -> tuple:
    return tuple(success if s == 200 else s for s in statuses)


TUTORIAL = ObjectId()  # the uploader wrote it
LIVE = {}
TRASHED = {"deleted_at": datetime(2026, 3, 1, tzinfo=UTC)}
FAILED_VIDEO = {"asset_type": "video", "transcode_status": "failed"}

RULES = [
    ("GET", "/usage", None, LIVE, ADMIN_ONLY),
    ("GET", "/trash", None, LIVE, ADMIN_ONLY),
    ("GET", "/tags", None, LIVE, EDITORS),
    ("GET", "/workers/status", None, LIVE, EDITORS),
    ("GET", "", None, LIVE, SIGNED_IN),
    ("GET", "/{id}", None, LIVE, OWNER_OR_EDITOR),
    ("GET", "/{id}/serve", None, LIVE, OWNER_OR_EDITOR),
    ("GET", "/{id}/refs", None, LIVE, EDITORS),
    ("GET", "/{id}/status", None, LIVE, SIGNED_IN),  # finding API-27
    (
        "POST",
        "/{id}/ref",
        {"tutorial_id": str(TUTORIAL), "block_id": "b"},
        LIVE,
        OWNER_OR_EDITOR,
    ),
    ("PATCH", "/{id}", {"alt_text": "A board"}, LIVE, OWNER_OR_EDITOR),
    ("POST", "/{id}/tags", {"tag": "wiring"}, LIVE, OWNER_OR_EDITOR),
    ("DELETE", "/{id}/tags/old", None, LIVE, OWNER_OR_EDITOR),
    ("POST", "/{id}/events/token", None, LIVE, OWNER_OR_EDITOR),
    (
        "POST",
        "/{id}/retry-transcode",
        None,
        FAILED_VIDEO,
        answering(OWNER_OR_EDITOR, 202),
    ),
    ("DELETE", "/{id}", None, LIVE, answering(OWNER_OR_EDITOR, 204)),
    ("POST", "/bulk-delete", {"ids": ["{id}"]}, LIVE, EDITORS),
    ("POST", "/{id}/restore", None, TRASHED, ADMIN_ONLY),
    ("DELETE", "/{id}/permanent", None, TRASHED, answering(ADMIN_ONLY, 204)),
]


@pytest.fixture(autouse=True)
def idle_worker(monkeypatch):
    """The worker's jobs are asked for over Redis; no worker runs here."""
    monkeypatch.setattr("routers.assets.worker_status", lambda: {"jobs": []})


@pytest.mark.parametrize(
    ("method", "path", "body", "state", "expected"),
    RULES,
    ids=[f"{r[0]} {r[1] or '/'}" for r in RULES],
)
async def test_each_route_answers_only_those_it_is_for(
    api, db, stored, tokens, method, path, body, state, expected
):
    owner = tokens.user("author")
    users = [
        None,
        tokens.user("student"),
        tokens.user("author"),
        owner,
        tokens.user("editor"),
        tokens.user("admin"),
    ]
    await db.tutorials.insert_one({"_id": TUTORIAL, "author_id": owner.id})
    got = []
    for user in users:
        doc = await add_asset(db, stored.assets, owner.id, tags=["old"], **state)
        before = await db.assets.find_one({"_id": doc["_id"]})
        r = await api.request(
            method,
            ASSETS + path.replace("{id}", doc["_id"]),
            json=json.loads(json.dumps(body).replace("{id}", doc["_id"])),
            headers=user.headers if user else {},
        )
        got.append(r.status_code)
        if r.status_code >= 400:
            # A refusal changes nothing, in the database or on disk.
            assert await db.assets.find_one({"_id": doc["_id"]}) == before
            assert any(doc["_id"] in f for f in stored.all())
    assert dict(zip(PEOPLE, got, strict=True)) == dict(
        zip(PEOPLE, expected, strict=True)
    )


async def test_students_and_visitors_cannot_upload(
    api, db, stored, kafka_events, tokens
):
    image = {"file": ("a.png", picture(), "image/png")}
    student = tokens.user("student")
    assert (await api.post(ASSETS, files=image)).status_code == 401
    r = await api.post(ASSETS, files=image, headers=student.headers)
    assert (r.status_code, r.json()["detail"]) == (
        403,
        "Only authors, editors and admins can upload files",
    )
    assert await db.assets.count_documents({}) == 0
    assert (stored.all(), kafka_events.events) == (set(), [])

    for role in ("author", "editor", "admin"):
        r = await api.post(ASSETS, files=image, headers=tokens.user(role).headers)
        assert r.status_code == 202, role


async def test_only_a_valid_access_token_signs_anyone_in(api, tokens):
    refused = {
        "a refresh token": mint_access_token(tokens.key(), "admin", type="refresh"),
        "an expired token": mint_access_token(tokens.key(), "admin", minutes=-1),
        "another key's token": mint_access_token("B" * 42 + "A", "admin"),
        "a token with no role": mint_access_token(tokens.key(), ""),
        "no token at all": "not-a-token",
    }
    for what, token in refused.items():
        r = await api.get(ASSETS, headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401, what


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "", None),
        ("GET", "/serve", None),
        ("GET", "/status", None),
        ("PATCH", "", {"alt_text": "x"}),
        ("POST", "/tags", {"tag": "x"}),
        ("DELETE", "/tags/x", None),
        ("POST", "/events/token", None),
        ("POST", "/retry-transcode", None),
        ("DELETE", "", None),
        ("POST", "/restore", None),
        ("DELETE", "/permanent", None),
    ],
)
async def test_a_file_that_does_not_exist(api, db, tokens, method, path, body):
    admin = tokens.user("admin")
    r = await api.request(
        method, f"{ASSETS}/no-such-file{path}", json=body, headers=admin.headers
    )
    assert r.status_code == 404
    assert await db.assets.count_documents({}) == 0
