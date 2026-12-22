"""The review and publishing workflow through the API (ADR-0009, PRD 6.8),
with a real MongoDB and Redis and a fake Kafka (Test Strategy TD-1).

These prove the shared fixtures on the most critical routes. The full matrix,
to 90% branch coverage, is roadmap P1-21. A test that carries out all of a
catalogued case names it (docs/testing/cases/publishing.md).
"""

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

TUTORIALS = "/api/v1/tutorials"


def page(text: str) -> dict:
    return {
        "schema_version": "1.0",
        "layout": [
            {
                "id": "b1",
                "type": "paragraph",
                "display_order": 0,
                "grid": {"x": 0, "y": 0, "w": 12, "h": 2},
                "props": {"text": text},
            }
        ],
    }


async def create(api, author) -> str:
    r = await api.post(TUTORIALS, json={"title": "Ohm's law"}, headers=author.headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def save(api, tutorial_id: str, user, text: str) -> str:
    """Save a version as `user`, taking the editing lock for it."""
    lock = await api.post(
        f"{TUTORIALS}/{tutorial_id}/lock/acquire", headers=user.headers
    )
    assert lock.status_code == 200, lock.text
    r = await api.put(
        f"{TUTORIALS}/{tutorial_id}/page-tree", json=page(text), headers=user.headers
    )
    assert r.status_code == 200, r.text
    released = await api.delete(
        f"{TUTORIALS}/{tutorial_id}/lock/release", headers=user.headers
    )
    assert released.status_code == 204
    return r.json()["version_id"]


async def act(api, tutorial_id: str, action: str, user, **kwargs):
    return await api.post(
        f"{TUTORIALS}/{tutorial_id}/{action}", headers=user.headers, **kwargs
    )


async def tutorial_in(api, db, status: str, tokens) -> tuple[str, str]:
    """A saved tutorial taken to `status` through the API: (id, reviewed version)."""
    author, admin = tokens.user("author"), tokens.user("admin")
    tutorial_id = await create(api, author)
    version = await save(api, tutorial_id, author, "Reviewed text")
    steps = [
        ("in_review", "submit", author),
        ("approved", "approve", admin),
        ("published", "publish", admin),
    ]
    order = ["draft"] + [s for s, _, _ in steps]
    for _, action, user in steps[: order.index(status)]:
        r = await act(api, tutorial_id, action, user)
        assert r.status_code == 200, r.text
    assert await status_of(db, tutorial_id) == status
    return tutorial_id, version


async def status_of(db, tutorial_id: str) -> str:
    return (await db.tutorials.find_one({"_id": ObjectId(tutorial_id)}))["status"]


async def test_readers_get_the_version_that_was_reviewed(api, db, kafka_events, tokens):
    author, editor, admin = (
        tokens.user("author"),
        tokens.user("editor"),
        tokens.user("admin"),
    )
    tutorial_id = await create(api, author)
    reviewed = await save(api, tutorial_id, author, "Reviewed text")
    assert (await act(api, tutorial_id, "submit", author)).status_code == 200
    later = await save(api, tutorial_id, author, "Written after the submit")
    kafka_events.clear()

    assert (await act(api, tutorial_id, "approve", editor)).status_code == 200
    r = await act(api, tutorial_id, "publish", admin)

    assert r.status_code == 200
    assert r.json() == {
        "status": "published",
        "review_version_id": reviewed,
        "approved_version_id": reviewed,
        "published_version_id": reviewed,
    }
    assert reviewed != later
    stored = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert (stored["status"], str(stored["published_version_id"])) == (
        "published",
        reviewed,
    )
    assert kafka_events.events == [
        (
            "tutorial.approved",
            {
                "tutorial_id": tutorial_id,
                "approved_by": editor.id,
                "version_id": reviewed,
            },
        ),
        ("tutorial.published", {"tutorial_id": tutorial_id, "slug": stored["slug"]}),
    ]


async def test_a_tutorial_never_saved_cannot_be_submitted(
    api, db, kafka_events, tokens
):
    """TC-PUB-02"""
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    kafka_events.clear()
    r = await act(api, tutorial_id, "submit", author)
    assert (r.status_code, r.json()["detail"]) == (
        422,
        "Save the tutorial before submitting it for review",
    )
    assert await status_of(db, tutorial_id) == "draft"
    assert kafka_events.events == []


async def add_author_account(db, tutorial_id: str) -> ObjectId:
    tutorial = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    author_id = ObjectId(tutorial["author_id"])
    await db.users.insert_one({"_id": author_id, "username": "ann", "role": "author"})
    return author_id


@pytest.mark.parametrize("role", ["editor", "admin", "author"])
async def test_only_the_author_submits(api, db, kafka_events, tokens, role):
    """TC-PUB-04: an editor, an admin and another author are refused."""
    tutorial_id, _ = await tutorial_in(api, db, "draft", tokens)
    await add_author_account(db, tutorial_id)
    kafka_events.clear()
    r = await act(api, tutorial_id, "submit", tokens.user(role))
    assert r.status_code == 403
    assert await status_of(db, tutorial_id) == "draft"
    assert kafka_events.events == []


async def test_an_admin_submits_once_the_author_is_gone(api, db, kafka_events, tokens):
    """TC-PUB-19: a deleted author's tutorial can still be corrected and
    published again. An inactive author is not a deleted one."""
    editor, admin = tokens.user("editor"), tokens.user("admin")
    tutorial_id, _ = await tutorial_in(api, db, "published", tokens)
    author_id = await add_author_account(db, tutorial_id)
    assert (await act(api, tutorial_id, "unpublish", admin)).status_code == 200
    corrected = await save(api, tutorial_id, admin, "Corrected text")

    await db.users.update_one({"_id": author_id}, {"$set": {"is_active": False}})
    assert (await act(api, tutorial_id, "submit", admin)).status_code == 403

    await db.users.delete_one({"_id": author_id})
    for other in (editor, tokens.user("author"), tokens.user("student")):
        assert (await act(api, tutorial_id, "submit", other)).status_code == 403
    assert await status_of(db, tutorial_id) == "draft"

    kafka_events.clear()
    r = await act(api, tutorial_id, "submit", admin)
    assert r.status_code == 200, r.text
    assert r.json()["review_version_id"] == corrected
    assert kafka_events.payloads("tutorial.submitted") == [
        {"tutorial_id": tutorial_id, "author_id": admin.id, "version_id": corrected}
    ]
    stored = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert stored["workflow"]["submitted_by"] == admin.id
    assert stored["author_id"] == str(author_id)  # the tutorial stays the author's

    for action in ("approve", "publish"):
        assert (await act(api, tutorial_id, action, admin)).status_code == 200
    assert await status_of(db, tutorial_id) == "published"


@pytest.mark.parametrize(
    "action, status, roles",
    [
        ("approve", "in_review", ["student", "viewer", "author"]),
        ("request-changes", "in_review", ["student", "viewer", "author"]),
        ("publish", "approved", ["student", "viewer", "author", "editor"]),
        ("unpublish", "published", ["student", "viewer", "author", "editor"]),
        ("archive", "draft", ["student", "viewer", "author", "editor"]),
    ],
)
async def test_other_roles_are_refused(
    api, db, kafka_events, tokens, action, status, roles
):
    tutorial_id, _ = await tutorial_in(api, db, status, tokens)
    kafka_events.clear()
    for role in roles:
        r = await act(api, tutorial_id, action, tokens.user(role))
        assert r.status_code == 403, f"{role} may {action}"
    assert await status_of(db, tutorial_id) == status
    assert kafka_events.events == []


async def test_an_action_in_the_wrong_status_is_refused_with_the_reason(
    api, db, tokens
):
    tutorial_id, _ = await tutorial_in(api, db, "draft", tokens)
    r = await act(api, tutorial_id, "approve", tokens.user("editor"))
    assert (r.status_code, r.json()["detail"]) == (
        422,
        "Tutorial must be 'in_review' to perform 'approve'",
    )
    assert await status_of(db, tutorial_id) == "draft"


async def test_request_changes_unpins_the_reviewed_version(api, db, tokens):
    tutorial_id, _ = await tutorial_in(api, db, "in_review", tokens)
    r = await act(api, tutorial_id, "request-changes", tokens.user("editor"))
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["review_version_id"]) == ("draft", None)


async def test_push_live_publishes_the_named_version(api, db, kafka_events, tokens):
    tutorial_id, reviewed = await tutorial_in(api, db, "published", tokens)
    editor = tokens.user("editor")
    fix = await save(api, tutorial_id, editor, "A fix")
    await save(api, tutorial_id, editor, "Not previewed yet")
    kafka_events.clear()
    r = await act(api, tutorial_id, "push-live", editor, json={"version_id": fix})
    assert r.status_code == 200
    assert r.json()["published_version_id"] == fix != reviewed
    assert kafka_events.topics == ["tutorial.published"]


async def test_push_live_refuses_another_tutorials_version(api, db, tokens):
    tutorial_id, reviewed = await tutorial_in(api, db, "published", tokens)
    _, other = await tutorial_in(api, db, "draft", tokens)
    r = await act(
        api, tutorial_id, "push-live", tokens.user("editor"), json={"version_id": other}
    )
    assert r.status_code == 422
    stored = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert str(stored["published_version_id"]) == reviewed


async def test_with_kafka_down_the_change_is_saved_and_the_event_queued(
    api, db, kafka_events, tokens
):
    """The change succeeds and its event waits in event_outbox (TAD RISK-14)."""
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await save(api, tutorial_id, author, "Text")
    kafka_events.down = True
    r = await act(api, tutorial_id, "submit", author)
    assert r.status_code == 200
    assert await status_of(db, tutorial_id) == "in_review"
    queued = await db.event_outbox.find().to_list(None)
    assert [(e["topic"], e["payload"]["tutorial_id"]) for e in queued] == [
        ("tutorial.submitted", tutorial_id)
    ]
