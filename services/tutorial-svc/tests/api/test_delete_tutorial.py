"""Deleting a tutorial removes what belongs to it (DATA_SCHEMA 13.4, D-5),
nothing written about it afterwards brings any of it back, and
scripts/migrations/0002-tutorial-orphans.py removes what earlier deletions
left, with a real MongoDB and Redis (Test Strategy TD-1)."""

import importlib.util
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

TUTORIALS = "/api/v1/tutorials"
MIGRATION = (
    Path(__file__).resolve().parents[4]
    / "scripts"
    / "migrations"
    / "0002-tutorial-orphans.py"
)
BELONGING = ("versions", "progress", "notifications", "asset_refs")

ALL, NONE = dict.fromkeys(BELONGING, 1), dict.fromkeys(BELONGING, 0)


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


async def with_account(db, user):
    """The token's user, with the account it stands for."""
    await db.users.insert_one(
        {"_id": ObjectId(user.id), "username": user.id, "email": f"{user.id}@x.test"}
    )
    return user


async def save(api, tutorial_id: str, user) -> None:
    lock = await api.post(
        f"{TUTORIALS}/{tutorial_id}/lock/acquire", headers=user.headers
    )
    assert lock.status_code == 200, lock.text
    r = await api.put(
        f"{TUTORIALS}/{tutorial_id}/page-tree", json=page("Text"), headers=user.headers
    )
    assert r.status_code == 200, r.text
    released = await api.delete(
        f"{TUTORIALS}/{tutorial_id}/lock/release", headers=user.headers
    )
    assert released.status_code == 204


async def add_progress_and_notifications(db, tutorial_id: str) -> None:
    """A reader's progress (ObjectId reference) and a notification (string
    reference, as the events carry it), as tutorial-svc writes them."""
    now = datetime.now(UTC)
    await db.progress.insert_one(
        {
            "user_id": ObjectId(),
            "tutorial_id": ObjectId(tutorial_id),
            "completed_blocks": [],
            "started_at": now,
        }
    )
    await db.notifications.insert_one(
        {
            "user_id": str(ObjectId()),
            "message": "Submitted for review",
            "event": "tutorial.submitted",
            "tutorial_id": tutorial_id,
            "read": False,
            "created_at": now,
        }
    )
    await db.asset_refs.insert_one(
        {"asset_id": "a1", "tutorial_id": tutorial_id, "component_id": "b1"}
    )


async def archive(db, tutorial_id: str) -> None:
    """Only an archived tutorial can be deleted (D-5)."""
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial_id)}, {"$set": {"status": "archived"}}
    )


async def counts(db, tutorial_id: str) -> dict[str, int]:
    either = {"tutorial_id": {"$in": [ObjectId(tutorial_id), tutorial_id]}}
    return {name: await db[name].count_documents(either) for name in BELONGING}


async def test_deleting_a_tutorial_removes_its_versions_progress_notifications_and_lock(
    api, db, tokens
):
    author, admin = tokens.user("author"), tokens.user("admin")
    gone, kept = await create(api, author), await create(api, author)
    for tutorial_id in (gone, kept):
        await save(api, tutorial_id, author)
        await add_progress_and_notifications(db, tutorial_id)
    await db.notifications.insert_one(
        {"user_id": "u1", "message": "Welcome", "tutorial_id": None}
    )
    # The author still has the one that goes open in the builder.
    assert (
        await api.post(f"{TUTORIALS}/{gone}/lock/acquire", headers=author.headers)
    ).status_code == 200
    before = await counts(db, kept)
    assert before == ALL

    await archive(db, gone)
    refused = await api.delete(f"{TUTORIALS}/{gone}", headers=author.headers)
    assert refused.status_code == 403
    assert await counts(db, gone) == before

    r = await api.delete(f"{TUTORIALS}/{gone}", headers=admin.headers)
    assert r.status_code == 204, r.text

    assert await db.tutorials.count_documents({"_id": ObjectId(gone)}) == 0
    assert await counts(db, gone) == NONE
    assert await counts(db, kept) == before
    assert await db.notifications.count_documents({"tutorial_id": None}) == 1
    lock = await api.get(f"{TUTORIALS}/{gone}/lock", headers=admin.headers)
    assert lock.json() == {"locked": False}


async def deleted_meanwhile(monkeypatch, module, db, tutorial_id: str) -> None:
    """Delete the tutorial just after `module` has checked it and before it
    writes its version, as an admin's delete could."""
    real = module.check_tree_sites

    async def check_then_delete(db_, layout):
        await real(db_, layout)
        await db.tutorials.delete_one({"_id": ObjectId(tutorial_id)})

    monkeypatch.setattr(module, "check_tree_sites", check_then_delete)


async def test_a_save_under_way_when_the_tutorial_goes_takes_its_version_back(
    api, db, tokens, monkeypatch
):
    import routers.pages as pages

    author = tokens.user("author")
    tutorial_id = await create(api, author)
    assert (
        await api.post(
            f"{TUTORIALS}/{tutorial_id}/lock/acquire", headers=author.headers
        )
    ).status_code == 200
    await deleted_meanwhile(monkeypatch, pages, db, tutorial_id)

    r = await api.put(
        f"{TUTORIALS}/{tutorial_id}/page-tree",
        json=page("Text"),
        headers=author.headers,
    )
    assert r.status_code == 404
    assert (
        await db.versions.count_documents({"tutorial_id": ObjectId(tutorial_id)}) == 0
    )


async def test_a_restore_under_way_when_the_tutorial_goes_takes_its_version_back(
    api, db, tokens, monkeypatch
):
    import routers.versions as versions

    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await save(api, tutorial_id, author)
    saved = await db.versions.find_one({"tutorial_id": ObjectId(tutorial_id)})
    assert (
        await api.post(
            f"{TUTORIALS}/{tutorial_id}/lock/acquire", headers=author.headers
        )
    ).status_code == 200
    await deleted_meanwhile(monkeypatch, versions, db, tutorial_id)

    r = await api.post(
        f"{TUTORIALS}/{tutorial_id}/versions/{saved['_id']}/restore",
        headers=author.headers,
    )
    assert r.status_code == 404
    # Only the earlier version, which the delete's own cleanup would remove.
    assert (
        await db.versions.count_documents({"tutorial_id": ObjectId(tutorial_id)}) == 1
    )


@pytest.mark.parametrize("status", ["draft", "in_review", "approved", "published"])
async def test_only_an_archived_tutorial_can_be_deleted(api, db, tokens, status):
    author, admin = tokens.user("author"), tokens.user("admin")
    tutorial_id = await create(api, author)
    await save(api, tutorial_id, author)
    await add_progress_and_notifications(db, tutorial_id)
    one = {"_id": ObjectId(tutorial_id)}
    await db.tutorials.update_one(one, {"$set": {"status": status}})

    r = await api.delete(f"{TUTORIALS}/{tutorial_id}", headers=admin.headers)
    assert (r.status_code, r.json()["type"].rsplit("/", 1)[-1]) == (
        409,
        "invalid-transition",
    )
    assert r.json()["detail"] == "Tutorial must be 'archived' to perform 'delete'"
    assert (r.json()["current_status"], "archive" in r.json()["allowed_actions"]) == (
        status,
        True,
    )
    assert await counts(db, tutorial_id) == ALL
    assert await db.tutorials.count_documents(one) == 1
    assert await db.audit_log.count_documents({"action": "tutorial.delete"}) == 0


@pytest.mark.parametrize("collection", [*BELONGING, "tutorials"])
async def test_a_delete_that_stops_part_way_is_finished_by_the_next(
    api, db, tokens, monkeypatch, collection
):
    """Whichever step fails, the tutorial is still there to be deleted again."""
    from pymongo.asynchronous.collection import AsyncCollection
    from pymongo.errors import AutoReconnect

    author, admin = tokens.user("author"), tokens.user("admin")
    tutorial_id = await create(api, author)
    await save(api, tutorial_id, author)
    await add_progress_and_notifications(db, tutorial_id)
    await archive(db, tutorial_id)
    url, one = f"{TUTORIALS}/{tutorial_id}", {"_id": ObjectId(tutorial_id)}

    with monkeypatch.context() as broken:
        for name in ("delete_many", "delete_one"):
            real = getattr(AsyncCollection, name)

            async def fails(self, *args, _real=real, **kwargs):
                if self.name == collection:
                    raise AutoReconnect("gone")
                return await _real(self, *args, **kwargs)

            broken.setattr(AsyncCollection, name, fails)
        with pytest.raises(AutoReconnect):
            await api.delete(url, headers=admin.headers)
    assert await db.tutorials.count_documents(one) == 1
    assert await db.audit_log.count_documents({"action": "tutorial.delete"}) == 0

    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    assert await db.tutorials.count_documents(one) == 0
    assert await counts(db, tutorial_id) == NONE
    assert (await api.delete(url, headers=admin.headers)).status_code == 404
    assert await db.audit_log.count_documents({"action": "tutorial.delete"}) == 1


async def test_a_second_pass_that_fails_doesnt_fail_the_delete(
    api, db, tokens, monkeypatch
):
    import routers.tutorials as tutorials

    real, calls = tutorials._delete_what_belongs_to, []

    async def fails_the_second_time(*args):
        calls.append(args)
        if len(calls) == 2:
            raise ConnectionError("durable Redis down")
        await real(*args)

    author, admin = tokens.user("author"), tokens.user("admin")
    tutorial_id = await create(api, author)
    await archive(db, tutorial_id)
    monkeypatch.setattr(tutorials, "_delete_what_belongs_to", fails_the_second_time)
    r = await api.delete(f"{TUTORIALS}/{tutorial_id}", headers=admin.headers)
    assert (r.status_code, len(calls)) == (204, 2)
    assert await db.tutorials.count_documents({"_id": ObjectId(tutorial_id)}) == 0


async def test_a_series_is_deleted_only_when_archived_and_with_its_versions(
    api, db, tokens
):
    author, admin = tokens.user("author"), tokens.user("admin")
    part = await create(api, author)
    content = {
        "title": "Basics",
        "summary": "Where to begin",
        "items": [{"tutorial_id": part}],
    }
    made = await api.post(
        "/api/v1/series", json={"content": content}, headers=author.headers
    )
    url = f"/api/v1/series/{made.json()['id']}"
    r = await api.delete(url, headers=admin.headers)
    assert (r.status_code, r.json()["current_status"]) == (409, "draft")
    assert await db.series_versions.count_documents({}) == 1

    assert (await api.post(f"{url}/archive", headers=admin.headers)).status_code == 200
    assert (await api.delete(url, headers=author.headers)).status_code == 403
    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    assert (await api.delete(url, headers=admin.headers)).status_code == 404
    assert await db.series.count_documents({}) == 0
    assert await db.series_versions.count_documents({}) == 0
    left = await db.tutorials.find_one({"_id": ObjectId(part)})
    assert (left["status"], left["series_id"]) == ("draft", None)


PROGRESS_WRITES = (
    ("PUT", "", {"read_percentage": 40}),
    (
        "POST",
        "/quiz",
        {"quiz_block_id": "q1", "score": 1, "max_score": 2, "passed": False},
    ),
    ("POST", "/flashcards/b1/progress", {"card_id": "c1", "known": True}),
    ("POST", "/procedure/b1/progress", {"step_id": "s1", "checked": True}),
)


@pytest.mark.parametrize(("method", "path", "body"), PROGRESS_WRITES)
async def test_a_reader_with_a_deleted_tutorial_open_brings_no_progress_back(
    api, db, tokens, method, path, body
):
    author, admin, reader = (
        tokens.user("author"),
        tokens.user("admin"),
        await with_account(db, tokens.user("student")),
    )
    tutorial_id = await create(api, author)
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial_id)}, {"$set": {"status": "published"}}
    )
    url = f"/api/v1/progress/{tutorial_id}{path}"
    theirs = {"tutorial_id": ObjectId(tutorial_id)}

    r = await api.request(method, url, json=body, headers=reader.headers)
    assert r.status_code == 200, r.text
    assert (
        await db.progress.count_documents(theirs) == 1
    )  # kept while the tutorial is there

    await archive(db, tutorial_id)
    assert (
        await api.delete(f"{TUTORIALS}/{tutorial_id}", headers=admin.headers)
    ).status_code == 204
    r = await api.request(method, url, json=body, headers=reader.headers)
    assert r.status_code == 404
    assert await db.progress.count_documents(theirs) == 0


TUTORIAL_EVENTS = (
    "tutorial.submitted",
    "tutorial.approved",
    "tutorial.published",
    "tutorial.unpublished",
)


class Sockets:
    """Stands in for the WebSocket hub: keeps what the consumer sends, and runs
    `while_sending` as it sends."""

    def __init__(self):
        self.sent: list = []
        self.while_sending: Callable[[], Awaitable[None]] | None = None

    async def send(self, *args):
        self.sent.append(args)
        if self.while_sending:
            await self.while_sending()


@pytest.fixture
def sockets(db, monkeypatch):
    """kafka/consumer.py on the test database, sending to a Sockets."""
    import kafka.consumer as consumer

    hub = Sockets()
    monkeypatch.setattr(consumer, "get_db", lambda: db)
    monkeypatch.setattr(consumer, "send_to_role", hub.send)
    monkeypatch.setattr(consumer, "send_to_user", hub.send)
    return hub


async def someone_for_the_roles(db) -> None:
    """Workflow events notify every active editor and admin."""
    await db.users.insert_one({"role": "admin", "is_active": True})


@pytest.mark.parametrize("topic", TUTORIAL_EVENTS)
async def test_a_late_event_about_a_deleted_tutorial_stores_and_sends_nothing(
    api, db, tokens, sockets, topic
):
    import kafka.consumer as consumer

    author = await with_account(db, tokens.user("author"))
    tutorial_id, admin = await create(api, author), tokens.user("admin")
    await someone_for_the_roles(db)
    about = {"tutorial_id": tutorial_id}
    await consumer._dispatch(topic, about)
    assert sockets.sent
    assert (
        await db.notifications.count_documents(about) >= 1
    )  # while the tutorial is there

    await archive(db, tutorial_id)
    assert (
        await api.delete(f"{TUTORIALS}/{tutorial_id}", headers=admin.headers)
    ).status_code == 204
    sockets.sent.clear()
    await consumer._dispatch(topic, about)
    assert sockets.sent == []
    assert await db.notifications.count_documents(about) == 0


@pytest.mark.parametrize("topic", TUTORIAL_EVENTS)
async def test_a_notification_stored_as_its_tutorial_goes_is_taken_back(
    api, db, tokens, sockets, topic
):
    """The tutorial goes after the consumer has looked it up and before it
    stores the notification, as an admin's delete could."""
    import kafka.consumer as consumer

    tutorial_id = await create(api, tokens.user("author"))
    await someone_for_the_roles(db)
    about = {"tutorial_id": tutorial_id}

    async def delete_it():
        await db.tutorials.delete_one({"_id": ObjectId(tutorial_id)})

    sockets.while_sending = delete_it
    await consumer._dispatch(topic, about)
    assert sockets.sent  # it went on to store, just after sending
    assert await db.notifications.count_documents(about) == 0


def load_migration():
    spec = importlib.util.spec_from_file_location("migration_0002", MIGRATION)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def test_the_migration_removes_only_what_deleted_tutorials_left(
    api, db, tokens, capsys
):
    author = tokens.user("author")
    left, kept = await create(api, author), await create(api, author)
    for tutorial_id in (left, kept):
        await save(api, tutorial_id, author)
        await add_progress_and_notifications(db, tutorial_id)
    await db.notifications.insert_one(
        {"user_id": "u1", "message": "Welcome", "tutorial_id": None}
    )
    await db.notifications.insert_one(
        {"user_id": "u1", "message": "Signed in on a new device"}
    )
    # Deleted as before the fix: the tutorial alone.
    await db.tutorials.delete_one({"_id": ObjectId(left)})
    migration = load_migration()

    assert migration.main([]) == 0
    out = capsys.readouterr().out
    assert "would remove" in out and "Nothing changed" in out
    assert await counts(db, left) == ALL

    assert migration.main(["--apply"]) == 0
    assert "Done." in capsys.readouterr().out
    assert await counts(db, left) == NONE
    assert await counts(db, kept) == ALL
    assert await db.notifications.count_documents({}) == 3
    assert await db.schema_migrations.find_one({"_id": "0002-tutorial-orphans"})

    assert migration.main(["--apply"]) == 0
    assert "Nothing belongs to a deleted tutorial" in capsys.readouterr().out


async def test_the_migration_keeps_a_tutorial_made_while_it_runs(api, db, tokens):
    """A tutorial missing from the migration's first list, because it was made
    meanwhile, is there when looked up again, and keeps its documents."""
    from pymongo import MongoClient

    from config import settings

    author = tokens.user("author")
    newer = await create(api, author)
    await save(api, newer, author)
    migration = load_migration()

    with MongoClient(settings.mongo_uri) as client:
        real = client[settings.mongo_db_name]

        class FirstListEmpty:
            """The database as the first read saw it: before `newer` was made."""

            tutorials = SimpleNamespace(
                find=lambda *a, **k: [], count_documents=real.tutorials.count_documents
            )

            def __getitem__(self, name):
                return real[name]

        found = migration.remove_orphans(FirstListEmpty(), apply=True)

    assert found["versions"] == (0, 0)
    assert await counts(db, newer) == NONE | {"versions": 1}
