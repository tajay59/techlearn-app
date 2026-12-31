"""References to people and tutorials are ObjectIds (Data Schema 3.2). Some are
still text: older ones, until the owner has run migration 0006, and those that
the previous release can only read that way. The service must work the same with
both, with a real MongoDB and Redis."""

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from bson import ObjectId

from techlearn_common.audit import record

pytestmark = pytest.mark.asyncio

TUTORIALS, NOTIFICATIONS = "/api/v1/tutorials", "/api/v1/notifications"
MIGRATIONS = Path(__file__).parents[4] / "scripts" / "migrations"
FORMS = pytest.mark.parametrize("stored", [str, ObjectId])


def migration(name: str):
    spec = importlib.util.spec_from_file_location("migration", MIGRATIONS / name)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def ok(response):
    assert response.status_code in (200, 201), response.text
    return response.json()


@pytest_asyncio.fixture
async def people(db, tokens):
    """An author, an editor and an admin, with accounts."""
    found = {role: tokens.user(role) for role in ("author", "editor", "admin")}
    await db.users.insert_many(
        [
            {
                "_id": ObjectId(user.id),
                "username": role,
                "email": f"{role}@example.org",
                "full_name": f"The {role}",
                "role": role,
                "is_active": True,
            }
            for role, user in found.items()
        ]
    )
    return found


async def published(api, people, title="Ohm's law") -> str:
    """A tutorial taken through the whole workflow; its ID."""
    author = people["author"].headers
    made = await ok(await api.post(TUTORIALS, json={"title": title}, headers=author))
    url = f"{TUTORIALS}/{made['id']}"
    await ok(await api.post(f"{url}/lock/acquire", headers=author))
    await ok(await api.put(f"{url}/page-tree", json={"layout": []}, headers=author))
    for role, step in [
        ("author", "submit"),
        ("editor", "approve"),
        ("admin", "publish"),
    ]:
        await ok(await api.post(f"{url}/{step}", headers=people[role].headers))
    return made["id"]


async def as_stored(db, stored) -> None:
    """Turn every reference the tests make into text, or into an ObjectId."""
    for name, fields in {
        "tutorials": [
            "author_id",
            "workflow.submitted_by",
            "workflow.approved_by",
            "workflow.published_by",
        ],
        "versions": ["created_by"],
        "notifications": ["user_id", "tutorial_id"],
    }.items():
        convert = "$toString" if stored is str else "$toObjectId"
        await db[name].update_many(
            {}, [{"$set": {f: {convert: f"${f}"} for f in fields}}]
        )


async def test_the_workflow_stores_people_as_references(api, db, people):
    await published(api, people)
    doc = await db.tutorials.find_one()
    assert doc["author_id"] == ObjectId(people["author"].id)
    workflow = doc["workflow"]
    assert [
        workflow["submitted_by"],
        workflow["approved_by"],
        workflow["published_by"],
    ] == [ObjectId(people[r].id) for r in ("author", "editor", "admin")]
    assert "current_version_id" not in doc
    # The previous release answers an ObjectId here with an error.
    version = await db.versions.find_one()
    assert version["created_by"] == people["author"].id


@FORMS
async def test_a_tutorial_reads_the_same_whichever_way(api, db, people, stored):
    tutorial_id = await published(api, people)
    await as_stored(db, stored)
    author = people["author"]
    url = f"{TUTORIALS}/{tutorial_id}"

    [mine] = (await ok(await api.get(TUTORIALS, headers=author.headers)))["data"]
    one = await ok(await api.get(url, headers=author.headers))
    assert mine["author_id"] == one["author_id"] == author.id
    assert one["workflow"]["approved_by"] == people["editor"].id
    [public] = (await ok(await api.get(f"{TUTORIALS}/published")))["data"]
    assert (public["author_id"], public["author_name"]) == (author.id, "The author")

    [version] = (await ok(await api.get(f"{url}/versions", headers=author.headers)))[
        "data"
    ]
    same = await ok(
        await api.get(f"{url}/versions/{version['id']}", headers=author.headers)
    )
    assert version["created_by"] == same["created_by"] == author.id


async def test_an_author_with_both_forms_counts_once(api, db, people):
    await published(api, people)
    second = await published(api, people, "Voltage")
    await db.tutorials.update_one(
        {"_id": ObjectId(second)}, {"$set": {"author_id": people["author"].id}}
    )
    stats = await ok(await api.get(f"{TUTORIALS}/public/stats"))
    assert (stats["tutorial_count"], stats["author_count"]) == (2, 1)


@FORMS
async def test_notifications_reach_their_reader_whichever_way(api, db, people, stored):
    tutorial, author = ObjectId(), people["author"]
    await db.notifications.insert_many(
        [
            {
                "user_id": stored(user),
                "event": "published",
                "message": "…",
                "tutorial_id": stored(str(tutorial)),
                "read": False,
                "created_at": datetime.now(UTC),
            }
            for user in (author.id, author.id, people["editor"].id)
        ]
    )
    mine = (await ok(await api.get(NOTIFICATIONS, headers=author.headers)))["data"]
    assert [(n["user_id"], n["tutorial_id"]) for n in mine] == [
        (author.id, str(tutorial))
    ] * 2
    await ok(
        await api.put(f"{NOTIFICATIONS}/{mine[0]['id']}/read", headers=author.headers)
    )
    assert await db.notifications.count_documents({"read": True}) == 1
    await ok(await api.put(f"{NOTIFICATIONS}/read-all", headers=author.headers))
    assert await db.notifications.count_documents({"read": True}) == 2
    everyones = await ok(
        await api.get(f"{NOTIFICATIONS}/admin/audit", headers=people["admin"].headers)
    )
    assert len(everyones["data"]) == 3


@FORMS
async def test_what_belongs_to_a_deleted_tutorial_goes(api, db, people, stored):
    tutorial_id = await published(api, people)
    await db.notifications.insert_one(
        {"user_id": people["author"].id, "tutorial_id": tutorial_id}
    )
    await as_stored(db, stored)
    admin = people["admin"].headers
    await ok(await api.post(f"{TUTORIALS}/{tutorial_id}/archive", headers=admin))
    r = await api.delete(f"{TUTORIALS}/{tutorial_id}", headers=admin)
    assert r.status_code == 204
    assert await db.versions.count_documents({}) == 0
    assert await db.notifications.count_documents({}) == 0


async def test_the_audit_log_finds_a_person(api, db, people):
    admin = people["admin"]
    await record(db, (admin.id, "admin"), "track.create", ObjectId())
    r = await api.get(
        "/api/v1/audit-log", params={"actor_id": admin.id}, headers=admin.headers
    )
    [entry] = (await ok(r))["data"]
    assert entry["actor"]["id"] == admin.id


async def test_the_migration_converts_what_is_text(api, db, people, capsys):
    tutorial_id = await published(api, people)
    await as_stored(db, str)
    await db.tutorials.insert_one({"slug": "odd", "author_id": "nobody"})
    await db.series.insert_one(
        {
            "slug": "s",
            "author_id": ObjectId(people["author"].id),
            "workflow": {"archived_by": people["admin"].id},
        }
    )
    await db.simulation_sites.insert_one(
        {"_id": "allow_list", "sites": [], "updated_by": people["admin"].id}
    )
    module = migration("0006-author-references.py")

    async def everything():
        return [await db[c].find().sort("_id", 1).to_list() for c in module.FIELDS]

    before = await everything()
    result = await module.migrate(db, apply=False)
    module.report(result, apply=False)
    out = capsys.readouterr().out
    assert "tutorials.workflow.approved_by: would convert 1" in out
    assert "not an ID: author_id 'nobody'" in out
    assert await everything() == before
    assert await db.schema_migrations.count_documents({}) == 0

    assert await module.migrate(db, apply=True) == result
    doc = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert doc["author_id"] == ObjectId(people["author"].id)
    assert doc["workflow"]["published_by"] == ObjectId(people["admin"].id)
    series = await db.series.find_one()
    assert series["workflow"]["archived_by"] == ObjectId(people["admin"].id)
    sites = await db.simulation_sites.find_one()
    assert sites["updated_by"] == ObjectId(people["admin"].id)
    assert (await db.tutorials.find_one({"slug": "odd"}))["author_id"] == "nobody"
    assert (await module.migrate(db, apply=True))["tutorials"]["fields"] == {}
    assert await db.schema_migrations.find_one({"_id": module.NAME})


async def test_the_leftover_fields_go(db, capsys):
    module = migration("0009-leftover-fields.py")
    for collection, field in module.LEFTOVERS:
        await db[collection].insert_one({"slug": f"{collection}-{field}", field: None})
    dry = await module.migrate(db, apply=False)
    assert set(dry.values()) == {1}
    assert await db.assets.count_documents({"public_url": {"$exists": True}}) == 1
    assert await module.migrate(db, apply=True) == dry
    module.report(dry, apply=True)
    assert "tutorials.current_version_id: removed from 1" in capsys.readouterr().out
    assert set((await module.migrate(db, apply=True)).values()) == {0}
    assert await db.assets.count_documents({}) == 2


# ---------------------------------------------------------------- start-up


async def test_a_deleted_default_track_stays_away(api, db):
    from main import _seed_tracks
    from utils.default_tracks import DEFAULT_TRACKS

    assert await db.tracks.count_documents({}) == len(DEFAULT_TRACKS)
    await db.tracks.delete_one({"slug": DEFAULT_TRACKS[0]["slug"]})
    await _seed_tracks(db)
    assert await db.tracks.count_documents({}) == len(DEFAULT_TRACKS) - 1


async def test_two_workers_that_start_at_once_add_the_tracks_once(api, db, overtake):
    from main import _seed_tracks
    from utils.default_tracks import DEFAULT_TRACKS

    at = 0
    await db.tracks.delete_many({})
    while await overtake(lambda: _seed_tracks(db), lambda: _seed_tracks(db), at):
        assert await db.tracks.count_documents({}) == len(DEFAULT_TRACKS)
        await db.tracks.delete_many({})
        at += 1
    assert at >= 2


async def test_the_published_list_reads_its_page_only(api, db):
    now = datetime.now(UTC)
    await db.tutorials.insert_many(
        [
            {
                "slug": f"t{i}",
                "status": "published",
                "published_at": now - timedelta(minutes=i),
            }
            for i in range(60)
        ]
    )
    query = db.tutorials.find({"status": "published"})
    plan = await query.sort([("published_at", -1), ("_id", -1)]).limit(5).explain()
    assert "status_1_published_at_-1" in str(plan["queryPlanner"]["winningPlan"])
    data = (await ok(await api.get(f"{TUTORIALS}/published?per_page=5&page=2")))["data"]
    assert [t["slug"] for t in data] == [f"t{i}" for i in range(5, 10)]


async def test_reading_records_expire(db):
    info = await db.notifications.index_information()
    assert info["created_at_1"]["expireAfterSeconds"] == 365 * 24 * 60 * 60
