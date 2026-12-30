"""The review and publishing workflow through the API (ADR-0009, PRD 6.8),
with a real MongoDB and Redis and a fake Kafka (Test Strategy TD-1).

A test that carries out all of a catalogued case names it
(docs/testing/cases/publishing.md).
"""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

from db.mongodb import get_db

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
        409,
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

    await db.users.update_one(
        {"_id": author_id}, {"$set": {"deleted_at": datetime.now(UTC)}}
    )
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
    assert stored["workflow"]["submitted_by"] == ObjectId(admin.id)
    assert str(stored["author_id"]) == str(author_id)  # the tutorial stays the author's

    for action in ("approve", "publish"):
        assert (await act(api, tutorial_id, action, admin)).status_code == 200
    assert await status_of(db, tutorial_id) == "published"


async def written_by(api, db, tokens, role: str, *staff: str):
    """A saved draft of someone with `role`, and an account for them and for
    each of `staff`: (its ID, its author, the others)."""
    author, *others = (tokens.user(r) for r in (role, *staff))
    for user, its_role in zip((author, *others), (role, *staff), strict=True):
        await db.users.insert_one(
            {
                "_id": ObjectId(user.id),
                "username": user.id,
                "role": its_role,
                "is_active": True,
            }
        )
    tutorial_id = await create(api, author)
    await save(api, tutorial_id, author, "By the staff")
    return tutorial_id, author, others


@pytest.mark.parametrize("role", ["editor", "admin"])
async def test_staff_submit_their_own_and_someone_else_approves(api, db, tokens, role):
    tutorial_id, author, (admin, editor) = await written_by(
        api, db, tokens, role, "admin", "editor"
    )
    r = await act(api, tutorial_id, "submit", author)
    assert r.status_code == 200, r.text
    r = await act(api, tutorial_id, "approve", author)
    assert (r.status_code, r.json()["detail"]) == (
        403,
        "Someone else has to approve a tutorial you wrote or submitted",
    )
    assert await status_of(db, tutorial_id) == "in_review"
    assert (await act(api, tutorial_id, "approve", editor)).status_code == 200
    stored = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert stored["workflow"]["approved_own"] is False
    assert (await act(api, tutorial_id, "publish", admin)).status_code == 200


async def test_the_only_admin_may_approve_their_own_and_it_is_recorded(api, db, tokens):
    """TC-PUB-20, its second step"""
    tutorial_id, admin, (second, _) = await written_by(
        api, db, tokens, "admin", "admin", "editor"
    )
    assert (await act(api, tutorial_id, "submit", admin)).status_code == 200
    assert (await act(api, tutorial_id, "approve", admin)).status_code == 403
    # An account that is switched off can't approve anything.
    await db.users.update_one(
        {"_id": ObjectId(second.id)}, {"$set": {"is_active": False}}
    )
    assert (await act(api, tutorial_id, "approve", admin)).status_code == 200
    stored = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert stored["workflow"]["approved_own"] is True
    assert stored["workflow"]["approved_by"] == ObjectId(admin.id)


async def test_the_only_editor_may_not_approve_their_own(api, db, tokens):
    tutorial_id, editor, _ = await written_by(api, db, tokens, "editor")
    assert (await act(api, tutorial_id, "submit", editor)).status_code == 200
    assert (await act(api, tutorial_id, "approve", editor)).status_code == 403


async def test_whoever_submits_for_a_deleted_author_does_not_approve(api, db, tokens):
    tutorial_id, author, (admin, second) = await written_by(
        api, db, tokens, "author", "admin", "admin"
    )
    await db.users.delete_one({"_id": ObjectId(author.id)})
    assert (await act(api, tutorial_id, "submit", admin)).status_code == 200
    assert (await act(api, tutorial_id, "approve", admin)).status_code == 403
    assert (await act(api, tutorial_id, "approve", second)).status_code == 200


async def test_out_of_the_archive_readers_wait_for_a_new_review(api, db, tokens):
    """TC-PUB-21"""
    admin = tokens.user("admin")
    tutorial_id, _ = await tutorial_in(api, db, "published", tokens)
    assert (await act(api, tutorial_id, "archive", admin)).status_code == 200
    assert await reads(api, db, tutorial_id) is None
    r = await act(api, tutorial_id, "unarchive", admin)
    assert (r.status_code, r.json()["status"]) == (200, "draft")
    assert r.json()["approved_version_id"] is None
    assert await reads(api, db, tutorial_id) is None
    assert (await act(api, tutorial_id, "publish", admin)).status_code == 409
    stored = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert stored["workflow"]["unarchived_by"] == ObjectId(admin.id)


# Who may do what, from which status, where it leads and what it announces
# (ADR-0009, PRD PUB-1 to PUB-5). Written out here, not read from the router, so
# a rule can't change without this table changing too.
STATUSES = ("draft", "in_review", "approved", "published", "archived")
WORKFLOW: dict[str, tuple[set[str], dict[str, str], str | None]] = {
    "submit": ({"its author"}, {"draft": "in_review"}, "tutorial.submitted"),
    "withdraw": ({"its author"}, {"in_review": "draft"}, None),
    "request-changes": (
        {"editor", "admin"},
        {"in_review": "draft", "approved": "draft"},
        None,
    ),
    "approve": ({"editor", "admin"}, {"in_review": "approved"}, "tutorial.approved"),
    "publish": ({"admin"}, {"approved": "published"}, "tutorial.published"),
    "unpublish": ({"admin"}, {"published": "draft"}, "tutorial.unpublished"),
    "archive": ({"admin"}, dict.fromkeys(STATUSES, "archived"), None),
    "unarchive": ({"admin"}, {"archived": "draft"}, None),
    "push-live": (
        {"editor", "admin"},
        {"published": "published"},
        "tutorial.published",
    ),
}


@pytest.mark.parametrize("action", WORKFLOW)
async def test_every_action_for_everyone_in_every_status(
    api, db, kafka_events, tokens, action
):
    """TC-PUB-09, and the API's part of the other refusals and of archiving."""
    may, moves, topic = WORKFLOW[action]
    tutorial_id, version = await tutorial_in(api, db, "draft", tokens)
    author_id = await add_author_account(db, tutorial_id)
    people = {
        "its author": tokens.user("author", sub=str(author_id)),
        "another author": tokens.user("author"),
        **{r: tokens.user(r) for r in ("student", "viewer", "editor", "admin")},
    }
    body = {"json": {"version_id": version}} if action == "push-live" else {}
    start = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    pinned = {
        "review_version_id": ObjectId(version),
        "approved_version_id": ObjectId(version),
    }
    for status in STATUSES:
        before = {**start, "status": status, "workflow": pinned}
        for who, user in people.items():
            await db.tutorials.replace_one({"_id": start["_id"]}, before)
            kafka_events.clear()
            r = await act(api, tutorial_id, action, user, **body)
            what = f"{who}, {action} from {status}: {r.status_code} {r.text}"
            if who in may and status in moves:
                assert r.status_code == 200, what
                assert r.json()["status"] == moves[status], what
                assert await status_of(db, tutorial_id) == moves[status], what
                assert kafka_events.topics == ([topic] if topic else []), what
                continue
            assert r.status_code == (409 if who in may else 403), what
            assert await db.tutorials.find_one({"_id": start["_id"]}) == before, what
            assert kafka_events.events == [], what


async def test_an_action_needs_a_signed_in_person_and_a_tutorial(api, db, tokens):
    tutorial_id, version = await tutorial_in(api, db, "draft", tokens)
    admin = tokens.user("admin")
    for action in WORKFLOW:
        body = {"version_id": version}
        r = await api.post(f"{TUTORIALS}/{tutorial_id}/{action}", json=body)
        assert r.status_code == 401, action
        for missing in (str(ObjectId()), "not-an-id"):
            r = await act(api, missing, action, admin, json=body)
            assert r.status_code == 404, action


async def on_learn(api) -> list[str]:
    r = await api.get(f"{TUTORIALS}/published")
    assert r.status_code == 200, r.text
    return [t["id"] for t in r.json()["data"]]


async def reads(api, db, tutorial_id: str) -> str | None:
    """The text a signed-out reader gets, None if there is no such page."""
    slug = (await db.tutorials.find_one({"_id": ObjectId(tutorial_id)}))["slug"]
    r = await api.get(f"{TUTORIALS}/by-slug/{slug}/page-tree")
    if r.status_code == 404:
        return None
    assert r.status_code == 200, r.text
    return r.json()["layout"][0]["props"]["text"]


async def test_readers_do_not_get_hidden_blocks(api, db, tokens):
    """Only the author, editors and admins do, on the draft."""
    admin = tokens.user("admin")
    tutorial_id, _ = await tutorial_in(api, db, "approved", tokens)
    assert (await act(api, tutorial_id, "publish", admin)).status_code == 200
    tutorial = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    version = {"_id": tutorial["published_version_id"]}
    tree = (await db.versions.find_one(version))["page_tree"]
    hidden = {**tree["layout"][0], "id": "hidden", "visible": False}
    tree["layout"].append(hidden)
    await db.versions.update_one(version, {"$set": {"page_tree": tree}})

    async def blocks(path: str, **kwargs) -> list[str]:
        r = await api.get(f"{TUTORIALS}/{path}/page-tree", **kwargs)
        assert r.status_code == 200, r.text
        return [b["id"] for b in r.json()["layout"]]

    assert "hidden" not in await blocks(f"by-slug/{tutorial['slug']}")
    assert "hidden" in await blocks(tutorial_id, headers=admin.headers)


@pytest.mark.parametrize("leave", ["unpublish", "archive"])
async def test_readers_see_each_step_at_once(api, db, tokens, leave):
    """Learn's list is cached, so every step that changes it clears the cache."""
    editor, admin = tokens.user("editor"), tokens.user("admin")
    tutorial_id, _ = await tutorial_in(api, db, "approved", tokens)
    assert (await on_learn(api), await reads(api, db, tutorial_id)) == ([], None)

    assert (await act(api, tutorial_id, "publish", admin)).status_code == 200
    assert await on_learn(api) == [tutorial_id]
    assert await reads(api, db, tutorial_id) == "Reviewed text"

    fix = await save(api, tutorial_id, editor, "A fix")
    assert await reads(api, db, tutorial_id) == "Reviewed text"
    r = await act(api, tutorial_id, "push-live", editor, json={"version_id": fix})
    assert r.status_code == 200
    assert await reads(api, db, tutorial_id) == "A fix"

    assert (await act(api, tutorial_id, leave, admin)).status_code == 200
    assert (await on_learn(api), await reads(api, db, tutorial_id)) == ([], None)


@pytest.mark.parametrize(
    ("action", "status", "unset", "detail"),
    [
        (
            "approve",
            "in_review",
            "review_version_id",
            "No version is pinned for review; request changes and submit again",
        ),
        (
            "publish",
            "approved",
            "approved_version_id",
            "No approved version to publish; request changes and submit again",
        ),
    ],
)
async def test_without_a_reviewed_version_nothing_goes_further(
    api, db, kafka_events, tokens, action, status, unset, detail
):
    """A tutorial put under review before versions were pinned (ADR-0009)."""
    tutorial_id, _ = await tutorial_in(api, db, status, tokens)
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial_id)}, {"$unset": {f"workflow.{unset}": ""}}
    )
    kafka_events.clear()
    r = await act(api, tutorial_id, action, tokens.user("admin"))
    assert (r.status_code, r.json()["detail"]) == (409, detail)
    assert await status_of(db, tutorial_id) == status
    assert kafka_events.events == []


async def test_an_approved_version_that_is_gone_is_not_published(api, db, tokens):
    tutorial_id, version = await tutorial_in(api, db, "approved", tokens)
    await db.versions.delete_one({"_id": ObjectId(version)})
    r = await act(api, tutorial_id, "publish", tokens.user("admin"))
    assert r.status_code == 409
    assert await status_of(db, tutorial_id) == "approved"


@pytest.mark.parametrize(
    ("action", "status"), [("approve", "in_review"), ("push-live", "published")]
)
async def test_of_two_actions_at_the_same_moment_the_second_is_refused(
    api, db, kafka_events, tokens, monkeypatch, action, status
):
    """Another admin archives it after this request has read it."""
    import routers.publishing as publishing

    tutorial_id, version = await tutorial_in(api, db, status, tokens)
    real = publishing._load

    async def load_then_archive(db_, id_):
        tutorial = await real(db_, id_)
        await get_db().tutorials.update_one(
            {"_id": tutorial["_id"]}, {"$set": {"status": "archived"}}
        )
        return tutorial

    monkeypatch.setattr(publishing, "_load", load_then_archive)
    kafka_events.clear()
    r = await act(
        api, tutorial_id, action, tokens.user("editor"), json={"version_id": version}
    )
    assert (r.status_code, r.json()["detail"]) == (
        409,
        "The tutorial changed meanwhile; reload and try again",
    )
    assert await status_of(db, tutorial_id) == "archived"
    assert kafka_events.events == []


async def test_an_action_in_the_wrong_status_is_refused_with_the_reason(
    api, db, tokens
):
    tutorial_id, _ = await tutorial_in(api, db, "draft", tokens)
    r = await act(api, tutorial_id, "approve", tokens.user("editor"))
    problem = r.json()
    assert (r.status_code, problem["type"].rsplit("/")[-1]) == (
        409,
        "invalid-transition",
    )
    assert problem["detail"] == "Tutorial must be 'in_review' to perform 'approve'"
    assert problem["current_status"] == "draft"
    assert problem["allowed_actions"] == []  # only its author submits a draft
    assert await status_of(db, tutorial_id) == "draft"
    editor = tokens.user("editor")
    own = await create(api, editor)
    r = await act(api, own, "approve", editor)
    assert r.json()["allowed_actions"] == ["submit"]


@pytest.mark.parametrize("status", ["in_review", "approved"])
async def test_request_changes_unpins_the_reviewed_version(api, db, tokens, status):
    """TC-PUB-22"""
    tutorial_id, _ = await tutorial_in(api, db, status, tokens)
    r = await act(api, tutorial_id, "request-changes", tokens.user("editor"))
    assert r.status_code == 200
    after = r.json()
    assert (after["status"], after["review_version_id"]) == ("draft", None)
    assert after["approved_version_id"] is None
    r = await act(api, tutorial_id, "publish", tokens.user("admin"))
    assert (r.status_code, r.json()["detail"]) == (
        409,
        "Tutorial must be 'approved' to perform 'publish'",
    )


async def test_the_author_takes_back_what_they_submitted(api, db, tokens):
    """TC-PUB-23"""
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await save(api, tutorial_id, author, "With a mistake")
    assert (await act(api, tutorial_id, "submit", author)).status_code == 200
    r = await act(api, tutorial_id, "withdraw", author)
    assert (r.status_code, r.json()["status"]) == (200, "draft")
    assert r.json()["review_version_id"] is None

    fixed = await save(api, tutorial_id, author, "Put right")
    r = await act(api, tutorial_id, "submit", author)
    assert (r.status_code, r.json()["review_version_id"]) == (200, fixed)

    assert (
        await act(api, tutorial_id, "approve", tokens.user("editor"))
    ).status_code == 200
    r = await act(api, tutorial_id, "withdraw", author)
    assert (r.status_code, r.json()["allowed_actions"]) == (409, [])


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


async def test_a_refusal_says_what_the_caller_may_do_instead(api, db, tokens):
    allowed = {
        "draft": ["submit", "archive"],
        "in_review": ["request-changes", "approve", "archive"],
        "approved": ["request-changes", "publish", "archive"],
        "archived": ["unarchive", "delete"],
    }
    for status, actions in allowed.items():
        reached = "draft" if status == "archived" else status
        tutorial_id, version = await tutorial_in(api, db, reached, tokens)
        if status == "archived":
            await act(api, tutorial_id, "archive", tokens.user("admin"))
        r = await act(
            api,
            tutorial_id,
            "push-live",
            tokens.user("admin"),
            json={"version_id": version},
        )
        assert (r.status_code, r.json()["current_status"]) == (409, status)
        assert r.json()["allowed_actions"] == actions, status
    tutorial_id, _ = await tutorial_in(api, db, "published", tokens)
    r = await act(api, tutorial_id, "approve", tokens.user("editor"))
    assert r.json()["allowed_actions"] == ["push-live"]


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
