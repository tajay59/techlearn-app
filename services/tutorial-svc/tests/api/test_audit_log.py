"""The audit log (Data Schema 5.18, PRD PUB-7): every workflow transition and
what an admin does here has an entry, and admins can read them, with a real
MongoDB and Redis."""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId

from db.indexes import AUDIT_LOG_TTL, INDEXES
from techlearn_common.indexes import ensure_indexes

pytestmark = pytest.mark.asyncio

AUDIT = "/api/v1/audit-log"
TUTORIALS = "/api/v1/tutorials"
LOCKS = f"{TUTORIALS}/admin/locks"
SERIES = "/api/v1/series"
TRACKS = "/api/v1/tracks"
AT = datetime(2026, 12, 16, 14, 2, 11, tzinfo=UTC)


async def create(api, author) -> str:
    r = await api.post(TUTORIALS, json={"title": "Ohm's law"}, headers=author.headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def save(api, tutorial_id: str, author) -> str:
    """The next version of the tutorial, saved under its lock."""
    lock = f"{TUTORIALS}/{tutorial_id}/lock"
    await api.post(f"{lock}/acquire", headers=author.headers)
    tree = {"page": {"id": "root", "type": "Page", "props": {}}, "blocks": []}
    r = await api.put(
        f"{TUTORIALS}/{tutorial_id}/page-tree", json=tree, headers=author.headers
    )
    assert r.status_code == 200, r.text
    await api.delete(f"{lock}/release", headers=author.headers)
    return r.json()["version_id"]


async def did(api, url: str, user, **kwargs):
    r = await api.post(url, headers=user.headers, **kwargs)
    assert r.is_success, f"{url}: {r.text}"
    return r.json()


async def recorded(db) -> list[dict]:
    """What was recorded, in order; the collection is then empty."""
    entries = await db.audit_log.find().sort("_id").to_list()
    await db.audit_log.delete_many({})
    return entries


async def test_every_step_of_a_tutorial_is_recorded(api, db, tokens):
    author, editor, admin = (tokens.user(r) for r in ("author", "editor", "admin"))
    tutorial_id = await create(api, author)
    url = f"{TUTORIALS}/{tutorial_id}"
    first = await save(api, tutorial_id, author)
    before = datetime.now(UTC) - timedelta(seconds=5)
    await did(api, f"{url}/submit", author)
    await did(api, f"{url}/request-changes", editor)
    await did(api, f"{url}/submit", author)
    await did(api, f"{url}/approve", editor)
    await did(api, f"{url}/publish", admin)
    second = await save(api, tutorial_id, author)
    await did(api, f"{url}/push-live", editor, json={"version_id": second})
    await did(api, f"{url}/unpublish", admin)
    await did(api, f"{url}/archive", admin)
    assert (await api.delete(url, headers=admin.headers)).status_code == 204

    entries = await recorded(db)
    one = {"version_id": first, "version_number": 1}
    two = {"version_id": second, "version_number": 2}
    steps = [
        ("submit", author, "draft", "in_review", one),
        ("request_changes", editor, "in_review", "draft", one),
        ("submit", author, "draft", "in_review", one),
        ("approve", editor, "in_review", "approved", one),
        ("publish", admin, "approved", "published", one),
        ("push_live", editor, "published", "published", two),
        ("unpublish", admin, "published", "draft", two),
        ("archive", admin, "draft", "archived", {}),
        ("delete", admin, "archived", None, {}),
    ]
    assert [
        (e["action"], e["actor_id"], e["actor_role"], e["details"]) for e in entries
    ] == [
        (
            f"tutorial.{action}",
            ObjectId(user.id),
            user.role,
            {"name": "Ohm's law", "from_status": from_status}
            | ({"to_status": to_status} if to_status else {})
            | version,
        )
        for action, user, from_status, to_status, version in steps
    ]
    assert {(e["target_type"], e["target_id"]) for e in entries} == {
        ("tutorial", tutorial_id)
    }
    assert all(before < e["at"].replace(tzinfo=UTC) for e in entries)


async def test_a_refused_step_isnt_recorded(api, db, tokens):
    author, editor, admin = (tokens.user(r) for r in ("author", "editor", "admin"))
    tutorial_id = await create(api, author)
    url = f"{TUTORIALS}/{tutorial_id}"
    for user, action in ((author, "submit"), (author, "approve"), (admin, "publish")):
        r = await api.post(f"{url}/{action}", headers=user.headers)
        assert r.status_code in (403, 409)
    for user in (author, editor):
        assert (await api.delete(url, headers=user.headers)).status_code == 403
        r = await api.delete(f"{LOCKS}/{tutorial_id}", headers=user.headers)
        assert r.status_code == 403
    r = await api.delete(f"{LOCKS}/{tutorial_id}", headers=admin.headers)
    assert r.status_code == 204  # nobody was editing: nothing was released
    assert await recorded(db) == []


async def test_every_step_of_a_series_is_recorded(api, db, tokens):
    author, editor, admin = (tokens.user(r) for r in ("author", "editor", "admin"))
    part = await create(api, author)
    content = {
        "title": "Basics",
        "summary": "Where to begin",
        "items": [{"tutorial_id": part}],
    }
    made = await did(api, SERIES, author, json={"content": content})
    url = f"{SERIES}/{made['id']}"
    await did(api, f"{url}/submit", author)
    await did(api, f"{url}/request-changes", editor)
    await did(api, f"{url}/submit", author)
    await did(api, f"{url}/approve", editor)
    await did(api, f"{url}/publish", admin)
    version = await db.series_versions.find_one()
    await did(api, f"{url}/push-live", admin, json={"version_id": str(version["_id"])})
    await did(api, f"{url}/unpublish", admin)
    await did(api, f"{url}/archive", admin)
    assert (await api.delete(url, headers=admin.headers)).status_code == 204

    entries = await recorded(db)
    assert [(e["action"], e["actor_role"]) for e in entries] == [
        ("series.submit", "author"),
        ("series.request_changes", "editor"),
        ("series.submit", "author"),
        ("series.approve", "editor"),
        ("series.publish", "admin"),
        ("series.push_live", "admin"),
        ("series.unpublish", "admin"),
        ("series.archive", "admin"),
        ("series.delete", "admin"),
    ]
    assert {(e["target_type"], e["target_id"]) for e in entries} == {
        ("series", made["id"])
    }
    assert {e["details"]["name"] for e in entries} == {"Basics"}
    for entry in entries[:7]:
        assert entry["details"]["version_id"] == str(version["_id"])
        assert entry["details"]["version_number"] == version["version_number"]


async def test_what_an_admin_changes_here_is_recorded(api, db, tokens):
    author, admin = tokens.user("author"), tokens.user("admin")
    tutorial_id = await create(api, author)
    lock = f"{TUTORIALS}/{tutorial_id}/lock"
    await did(api, f"{lock}/acquire", author)
    for _ in range(2):  # the second time there is nothing to release
        r = await api.delete(f"{LOCKS}/{tutorial_id}", headers=admin.headers)
        assert r.status_code == 204

    new = {"slug": "physics", "name": "Physics", "order": 1}
    track = await did(api, TRACKS, admin, json=new)
    url = f"{TRACKS}/{track['id']}"
    for change in ({"order": 1}, {"order": 2}):  # the first changes nothing
        r = await api.put(url, json=change, headers=admin.headers)
        assert r.status_code == 200, r.text
    assert (await api.delete(url, headers=admin.headers)).status_code == 204

    for _ in range(2):  # the second time the list is what it was
        r = await api.put(
            f"{TUTORIALS}/simulation-sites",
            json={"sites": ["example.org"]},
            headers=admin.headers,
        )
        assert r.status_code == 200, r.text

    assert [
        (e["action"], e["target_type"], e["target_id"], e["details"])
        for e in await recorded(db)
    ] == [
        ("lock.force_release", "lock", tutorial_id, {"name": "Ohm's law"}),
        ("track.create", "track", track["id"], {"name": "Physics"}),
        (
            "track.update",
            "track",
            track["id"],
            {"name": "Physics", "changed_fields": ["order"]},
        ),
        ("track.delete", "track", track["id"], {"name": "Physics"}),
        (
            "settings.update",
            "settings",
            "platform",
            {"changed_fields": ["simulation_sites"]},
        ),
    ]


# ---------------------------------------------------------------- reading it


def entry(action: str, actor, target_id: str, minutes: int = 0, **details) -> dict:
    kind = action.partition(".")[0]
    return {
        "_id": ObjectId(),
        "at": AT + timedelta(minutes=minutes),
        "actor_id": ObjectId(actor.id) if actor else None,
        "actor_role": actor.role if actor else "system",
        "action": action,
        "target_type": kind,
        "target_id": target_id,
        **({"details": details} if details else {}),
    }


async def read(api, user, **params) -> list[dict]:
    r = await api.get(AUDIT, params=params, headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()["data"]


async def test_admins_read_who_did_what_newest_first(api, db, tokens):
    admin, editor = tokens.user("admin"), tokens.user("editor")
    gone, tutorial_id, asset_id = str(ObjectId()), str(ObjectId()), str(ObjectId())
    await db.users.insert_many(
        [
            {"_id": ObjectId(admin.id), "username": "ann", "full_name": "Ann Admin"},
            {"_id": ObjectId(gone), "username": "x", "full_name": "Bob Author"},
        ]
    )
    await db.audit_log.insert_many(
        [
            entry(
                "tutorial.submit",
                editor,
                tutorial_id,
                name="Ohm's law",
                from_status="draft",
                to_status="in_review",
                version_id=tutorial_id,
                version_number=4,
            ),
            entry("user.role_change", admin, gone, 1, role_from="author", role_to="x"),
            entry("asset.purge", None, asset_id, 2),
        ]
    )
    r = await api.get(AUDIT, headers=admin.headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["meta"] == {"total": 3, "page": 1, "per_page": 20, "pages": 1}
    ids = [e.pop("id") for e in body["data"]]
    assert ids == [
        str(e["_id"]) for e in await db.audit_log.find().sort("at", -1).to_list()
    ]
    assert body["data"] == [
        {
            "at": "2026-12-16T14:04:11Z",
            "action": "asset.purge",
            "actor": {"id": None, "name": None, "role": "system"},
            "target": {"type": "asset", "id": asset_id, "name": None},
            "details": {},
        },
        {
            "at": "2026-12-16T14:03:11Z",
            "action": "user.role_change",
            "actor": {"id": admin.id, "name": "Ann Admin", "role": "admin"},
            "target": {"type": "user", "id": gone, "name": "Bob Author"},
            "details": {"role_from": "author", "role_to": "x"},
        },
        {
            "at": "2026-12-16T14:02:11Z",
            "action": "tutorial.submit",
            # Nothing is left of this account.
            "actor": {"id": editor.id, "name": None, "role": "editor"},
            "target": {"type": "tutorial", "id": tutorial_id, "name": "Ohm's law"},
            "details": {
                "from_status": "draft",
                "to_status": "in_review",
                "version_id": tutorial_id,
                "version_number": 4,
            },
        },
    ]


async def test_only_admins_read_the_audit_log(api, db, tokens):
    assert (await api.get(AUDIT)).status_code == 401
    for role in ("viewer", "author", "editor"):
        r = await api.get(AUDIT, headers=tokens.user(role).headers)
        assert r.status_code == 403, role


async def test_the_filters_narrow_the_list_together(api, db, tokens):
    ann, bob = tokens.user("admin"), tokens.user("admin")
    one, two = str(ObjectId()), str(ObjectId())
    entries = [
        entry("tutorial.submit", ann, one, 5),
        entry("tutorial.approve", bob, one, 4),
        entry("tutorial.approve", ann, two, 3),
        entry("track.create", ann, two, 2),
        entry("asset.purge", None, one, 1),
    ]
    await db.audit_log.insert_many(entries)

    async def found(**params) -> list[int]:
        order = [str(e["_id"]) for e in entries]
        return [order.index(e["id"]) for e in await read(api, ann, **params)]

    assert await found() == [0, 1, 2, 3, 4]
    assert await found(action="tutorial.approve") == [1, 2]
    assert await found(action=["tutorial.submit", "asset.purge"]) == [0, 4]
    assert await found(target_type="tutorial") == [0, 1, 2]
    assert await found(target_type=["track", "asset"]) == [3, 4]
    assert await found(target_id=one) == [0, 1, 4]
    assert await found(actor_id=bob.id) == [1]
    assert await found(actor_id=ann.id, target_id=two, target_type="track") == [3]
    assert await found(actor_id="nobody") == []
    for wrong in ({"action": "tutorial.sing"}, {"target_type": "person"}):
        r = await api.get(AUDIT, params=wrong, headers=ann.headers)
        assert r.status_code == 422


async def test_the_audit_log_pages_like_every_list(api, db, tokens):
    """All entries once, even when several were stored in the same instant."""
    admin = tokens.user("admin")
    entries = [entry("track.create", admin, str(ObjectId())) for _ in range(5)]
    await db.audit_log.insert_many(entries)
    ids = []
    for page in (1, 2, 3):
        r = await api.get(
            AUDIT, params={"page": page, "per_page": 2}, headers=admin.headers
        )
        assert r.json()["meta"] == {"total": 5, "page": page, "per_page": 2, "pages": 3}
        ids += [e["id"] for e in r.json()["data"]]
    assert ids == [str(e["_id"]) for e in reversed(entries)]


async def test_entries_are_kept_for_two_years(db):
    for _ in range(2):  # every worker does this at start-up
        await ensure_indexes(db, INDEXES)
    indexes = await db.audit_log.index_information()
    assert indexes["at_1"]["expireAfterSeconds"] == AUDIT_LOG_TTL == 63_072_000
    assert {"target_type_1_target_id_1_at_-1", "action_1_at_-1"} <= set(indexes)
