"""Which versions are kept for ever and which go (utils/retention.py,
DATA_SCHEMA 13.2, D-1), with a real MongoDB. Deleting a version can't be
undone, so each reason to keep one is tried through the workflow itself."""

import asyncio
import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from bson import ObjectId

from db.mongodb import get_db
from utils import retention

pytestmark = pytest.mark.asyncio

TUTORIALS, SERIES = "/api/v1/tutorials", "/api/v1/series"
MIGRATION = (
    Path(__file__).parents[4] / "scripts" / "migrations" / "0004-version-pins.py"
)
NIGHT = datetime(2026, 12, 25, 4, tzinfo=UTC)


async def ok(response) -> dict:
    assert response.status_code in (200, 201), response.text
    return response.json()


class Tutorial:
    """A tutorial of `author`, who keeps its editing lock."""

    def __init__(self, api, author, tutorial_id: str):
        self.api, self.author, self.id = api, author, tutorial_id
        self.url = f"{TUTORIALS}/{tutorial_id}"

    async def save(self, **fields) -> ObjectId:
        body = {"layout": [], **fields}
        r = await self.api.put(
            f"{self.url}/page-tree", json=body, headers=self.author.headers
        )
        return ObjectId((await ok(r))["version_id"])

    async def act(self, action: str, user, **json):
        return await self.api.post(
            f"{self.url}/{action}", headers=user.headers, json=json
        )


@pytest_asyncio.fixture
async def tutorial(api, tokens):
    author = tokens.user("author")
    made = await ok(
        await api.post(TUTORIALS, json={"title": "Ohm's law"}, headers=author.headers)
    )
    one = Tutorial(api, author, made["id"])
    await ok(await one.act("lock/acquire", author))
    return one


async def fill(
    db, owner: str, count: int, versions="versions", **fields
) -> list[ObjectId]:
    """`count` newer versions, as plain saves write them; oldest first."""
    _, field = retention.OWNERS[versions]
    last = await db[versions].find_one(
        {field: ObjectId(owner)}, sort=[("version_number", -1)]
    )
    start = last["version_number"] + 1 if last else 1
    docs = [
        {
            field: ObjectId(owner),
            "version_number": start + n,
            "label": None,
            **retention.new_pins(None),
            **fields,
        }
        for n in range(count)
    ]
    return (await db[versions].insert_many(docs)).inserted_ids


async def ids(db, versions="versions") -> set[ObjectId]:
    return set(await db[versions].distinct("_id"))


async def pins(db, version_id, versions="versions") -> list[str]:
    return (await db[versions].find_one({"_id": version_id}))["pinned_by"]


async def test_the_50_newest_saves_are_kept_per_tutorial(api, db, tokens, tutorial):
    first = await tutorial.save()
    saves = [first, *await fill(db, tutorial.id, 59)]
    small = await fill(db, str(ObjectId()), 50)
    assert await retention.prune(db) == {"versions": 10, "series_versions": 0}
    assert await ids(db) == {*saves[10:], *small}
    # The working draft is still there, and the next save counts on from it.
    r = await api.get(f"{tutorial.url}/versions", headers=tutorial.author.headers)
    assert (await ok(r))["data"][0]["version_number"] == 60
    assert await retention.prune(db) == {"versions": 0, "series_versions": 0}


async def test_named_reviewed_approved_and_published_versions_are_never_deleted(
    db, tokens, tutorial
):
    """However many newer ones there are, and also once the tutorial points at
    another version."""
    author, editor, admin = tutorial.author, tokens.user("editor"), tokens.user("admin")
    plain = await tutorial.save()
    named = await tutorial.save(_label="Before the exam")
    sent_back = await tutorial.save()
    await ok(await tutorial.act("submit", author))
    await ok(await tutorial.act("request-changes", editor))
    approved_only = await tutorial.save()
    await ok(await tutorial.act("submit", author))
    await ok(await tutorial.act("approve", editor))
    # Sent round again without being published
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial.id)},
        {"$set": {"status": "draft"}, "$unset": {"workflow": ""}},
    )
    published = await tutorial.save()
    await ok(await tutorial.act("submit", author))
    await ok(await tutorial.act("approve", editor))
    await ok(await tutorial.act("publish", admin))
    pushed = await tutorial.save()
    await ok(await tutorial.act("push-live", editor, version_id=str(pushed)))
    latest = await tutorial.save()
    await ok(await tutorial.act("push-live", editor, version_id=str(latest)))
    r = await tutorial.act(f"versions/{plain}/restore", author)
    restored = ObjectId((await ok(r))["version_id"])

    expected = {
        named: ["label"],
        sent_back: ["review"],
        approved_only: ["review", "approved"],
        published: ["review", "approved", "published"],
        pushed: ["published"],
        latest: ["published"],
        restored: ["label"],
    }
    assert {v: await pins(db, v) for v in expected} == expected

    newer = await fill(db, tutorial.id, 200)
    assert (await retention.prune(db))["versions"] == 151
    assert await ids(db) == {*expected, *newer[150:]}
    assert plain not in await ids(db)


async def test_series_versions_follow_the_same_rule(api, db, tokens, tutorial):
    author, editor, admin = tutorial.author, tokens.user("editor"), tokens.user("admin")
    content = {
        "title": "Circuits",
        "summary": "From Ohm's law on",
        "items": [{"tutorial_id": tutorial.id}],
    }
    made = await ok(
        await api.post(SERIES, json={"content": content}, headers=author.headers)
    )
    url, number = f"{SERIES}/{made['id']}", 1

    async def save(label=None) -> ObjectId:
        nonlocal number
        body = {"content": content, "base_version_number": number, "label": label}
        saved = await ok(
            await api.put(f"{url}/content", json=body, headers=author.headers)
        )
        number = saved["version_number"]
        return ObjectId(saved["version_id"])

    async def act(action, user, **json):
        await ok(await api.post(f"{url}/{action}", headers=user.headers, json=json))

    [plain] = await ids(db, "series_versions")
    named = await save("With the lab")
    published = await save()
    await act("submit", author)
    await act("approve", editor)
    await act("publish", admin)
    pushed = await save()
    await act("push-live", editor, version_id=str(pushed))
    last = await save()
    await act("push-live", editor, version_id=str(last))
    expected = {
        named: ["label"],
        published: ["review", "approved", "published"],
        pushed: ["published"],
        last: ["published"],
    }
    assert {v: await pins(db, v, "series_versions") for v in expected} == expected
    newer = await fill(db, made["id"], 60, "series_versions")
    assert await retention.prune(db) == {"versions": 0, "series_versions": 11}
    assert await ids(db, "series_versions") == {*expected, *newer[10:]}
    assert plain not in await ids(db, "series_versions")


async def test_a_version_the_previous_release_published_is_kept(db, tutorial):
    """After a rollback, that release moves the pointers without a pin."""
    owner = {"_id": ObjectId(tutorial.id)}
    three = await fill(db, tutorial.id, 3)
    for field, version in zip(
        (
            "published_version_id",
            "workflow.review_version_id",
            "workflow.approved_version_id",
        ),
        three,
        strict=True,
    ):
        await db.tutorials.update_one(owner, {"$set": {field: version}})
    newer = await fill(db, tutorial.id, 50)
    assert (await retention.prune(db))["versions"] == 0
    assert await ids(db) == {*three, *newer}
    assert [(await pins(db, v)) for v in three] == [
        ["published"],
        ["review"],
        ["approved"],
    ]


async def test_versions_from_before_the_pins_are_left_alone(db, tutorial):
    old = await fill(db, tutorial.id, 70)
    await db.versions.update_many({}, {"$unset": {"pinned_by": "", "pins_tracked": ""}})
    # As the previous release writes a series' versions
    before = await fill(db, str(ObjectId()), 70, "series_versions")
    await db.series_versions.update_many({}, {"$unset": {"pins_tracked": ""}})
    newer = await fill(db, tutorial.id, 60)
    assert await retention.prune(db) == {"versions": 10, "series_versions": 0}
    assert await ids(db) == {*old, *newer[10:]}
    assert await ids(db, "series_versions") == set(before)


@pytest.mark.parametrize(
    "change", [{"pinned_by": ["review"]}, {"label": "Keep"}, {"pins_tracked": False}]
)
async def test_a_version_pinned_during_the_run_is_kept(
    db, tutorial, monkeypatch, change
):
    saves = await fill(db, tutorial.id, 52)
    real = retention.surplus

    def meanwhile(versions, pinned=()):
        going = real(versions, pinned)
        assert {v["_id"] for v in going} == set(saves[:2])
        return going

    read = retention.rule_fields

    async def then_changed(*args):
        docs = await read(*args)
        await db.versions.update_one({"_id": saves[0]}, {"$set": change})
        return docs

    monkeypatch.setattr(retention, "surplus", meanwhile)
    monkeypatch.setattr(retention, "rule_fields", then_changed)
    assert (await retention.prune(db))["versions"] == 1
    assert await ids(db) == {saves[0], *saves[2:]}


async def test_a_version_that_is_gone_cant_enter_the_workflow(
    api, db, tokens, tutorial, monkeypatch
):
    """The nightly run took it between the read and the pin: nothing may point
    at it."""
    from main import app

    editor, admin = tokens.user("editor"), tokens.user("admin")
    version = await tutorial.save()

    class Versions:
        """Loses the version just before it is pinned."""

        def __getattr__(self, name):
            return getattr(db.versions, name)

        async def update_one(self, *args, **kwargs):
            await db.versions.delete_many({})
            return await db.versions.update_one(*args, **kwargs)

    class Db:
        versions = Versions()

        def __getitem__(self, name):
            return self.versions if name == "versions" else db[name]

        def __getattr__(self, name):
            return db[name]

    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: Db())
    kept = await db.versions.find_one({"_id": version})
    steps = [
        ("draft", "submit", tutorial.author, {}),
        ("in_review", "approve", editor, {}),
        ("approved", "publish", admin, {}),
        ("published", "push-live", editor, {"version_id": str(version)}),
    ]
    workflow = {"review_version_id": version, "approved_version_id": version}
    for status, action, user, body in steps:
        await db.versions.replace_one({"_id": version}, kept, upsert=True)
        before = {"status": status, "workflow": workflow, "published_version_id": None}
        await db.tutorials.update_one({"_id": kept["tutorial_id"]}, {"$set": before})
        r = await tutorial.act(action, user, **body)
        assert r.status_code == 409, (action, r.text)
        after = await db.tutorials.find_one({"_id": kept["tutorial_id"]})
        assert {field: after[field] for field in before} == before, action


@pytest_asyncio.fixture
async def no_job(db):
    """Without the run that the service itself has planned at its start."""
    await retention.stop()
    await db.scheduled_jobs.delete_many({})


async def test_one_worker_does_the_night(db, no_job):
    evening = NIGHT - timedelta(hours=5)
    # The first start makes a date: nothing is deleted at once.
    assert not any(
        await asyncio.gather(*(retention.claim_night(db, evening) for _ in range(5)))
    )
    assert await db.scheduled_jobs.count_documents({}) == 1
    due = NIGHT + timedelta(minutes=3)
    assert sorted(
        await asyncio.gather(*(retention.claim_night(db, due) for _ in range(5)))
    ) == [False, False, False, False, True]
    assert not await retention.claim_night(db, NIGHT + timedelta(hours=23))
    # The site was off for a few nights: one run makes up for them.
    later = NIGHT + timedelta(days=3, hours=6)
    assert await retention.claim_night(db, later)
    assert not await retention.claim_night(db, later + timedelta(hours=1))


async def test_a_run_is_noted_and_a_night_not_due_does_nothing(db, tutorial, no_job):
    await fill(db, tutorial.id, 53)
    assert not await retention.run_if_due(db, NIGHT - timedelta(hours=1))
    assert await db.versions.count_documents({}) == 53
    assert await retention.run_if_due(db, NIGHT)
    assert await db.versions.count_documents({}) == 50
    job = await db.scheduled_jobs.find_one({})
    assert job["last_result"] == {"versions": 3, "series_versions": 0}
    assert job["last_finished_at"]


async def test_the_service_looks_every_so_often_and_survives_a_failure(
    monkeypatch, db, no_job
):
    looks, enough = [], asyncio.Event()

    async def run_if_due(_db, now):
        looks.append(now)
        if len(looks) == 3:
            enough.set()
        raise RuntimeError("MongoDB is down")

    monkeypatch.setattr(retention, "get_db", lambda: db)
    monkeypatch.setattr(retention, "run_if_due", run_if_due)
    monkeypatch.setattr(retention, "_LOOK_EVERY", 0.01)
    await retention.start()
    await asyncio.wait_for(enough.wait(), 5)
    await retention.stop()
    count = len(looks)
    await asyncio.sleep(0.05)
    assert len(looks) == count


async def test_a_versions_pins_arent_in_the_api(api, tutorial):
    version = await tutorial.save()
    for path in ("versions", f"versions/{version}"):
        r = await api.get(f"{tutorial.url}/{path}", headers=tutorial.author.headers)
        assert "pin" not in r.text, path


async def test_the_migration_counts_first_and_deletes_nothing_itself(
    api, db, tokens, tutorial, capsys
):
    editor = tokens.user("editor")
    recorded = await tutorial.save()  # reviewed; only the audit log still says so
    await ok(await tutorial.act("submit", tutorial.author))
    await ok(await tutorial.act("request-changes", editor))
    current = await tutorial.save()
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial.id)}, {"$set": {"published_version_id": current}}
    )
    named = await fill(db, tutorial.id, 1, label="Restored from v1")
    old = await fill(db, tutorial.id, 63)
    await db.versions.update_many({}, {"$unset": {"pinned_by": "", "pins_tracked": ""}})
    before = await db.versions.find().sort("_id").to_list()

    spec = importlib.util.spec_from_file_location("migration_0004", MIGRATION)
    assert spec and spec.loader
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)

    assert await asyncio.to_thread(migration.main, []) == 0
    out = capsys.readouterr().out
    assert "versions: 66, of which 66 from before" in out
    assert "1 label, 1 review, 0 approved, 1 published" in out
    assert f'tutorial "Ohm\'s law" ({tutorial.id}): 13 of 66 go\n' in out
    assert "the next night would delete: 13" in out and "Nothing changed" in out
    assert await db.versions.find().sort("_id").to_list() == before
    assert await db.schema_migrations.count_documents({}) == 0
    assert (await retention.prune(db))["versions"] == 0

    for _ in range(2):  # it can be run again
        assert await asyncio.to_thread(migration.main, ["--apply"]) == 0
        assert "Nothing is deleted yet" in capsys.readouterr().out
        assert await db.versions.count_documents({}) == 66
    assert await db.schema_migrations.find_one({"_id": "0004-version-pins"})
    assert (await retention.prune(db))["versions"] == 13
    assert await ids(db) == {recorded, current, *named, *old[13:]}
