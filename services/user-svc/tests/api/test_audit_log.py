"""What an admin does to accounts is recorded (Data Schema 5.18, D-3), with a real
MongoDB and a fake Kafka."""

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

USERS = "/api/v1/users"
INVITE = {"email": "ann@example.com", "full_name": "Ann Example", "role": "author"}


async def test_each_change_to_an_account_has_its_entry(api, db, tokens):
    admin = tokens.user("admin")
    for role in ("author", "editor"):  # a second invitation replaces the first
        r = await api.post(
            f"{USERS}/invite", json={**INVITE, "role": role}, headers=admin.headers
        )
        assert r.status_code == 201, r.text
    person = r.json()["id"]
    url = f"{USERS}/{person}"
    for change in (
        {"is_active": True},
        {"role": "author", "is_active": False},
        {"full_name": "Ann Other", "role": "author", "is_active": False},  # as it was
    ):
        r = await api.put(url, json=change, headers=admin.headers)
        assert r.status_code == 200, r.text
    assert (await api.delete(url, headers=admin.headers)).status_code == 204

    entries = await db.audit_log.find().sort("_id").to_list()
    assert [(e["action"], e.get("details")) for e in entries] == [
        ("user.invite", {"role": "author"}),
        ("user.invite", {"role": "editor"}),
        ("user.activate", None),
        ("user.role_change", {"role_from": "editor", "role_to": "author"}),
        ("user.deactivate", None),
        ("user.delete", None),
    ]
    assert {(e["target_type"], e["target_id"]) for e in entries} == {("user", person)}
    assert {(e["actor_id"], e["actor_role"]) for e in entries} == {
        (ObjectId(admin.id), "admin")
    }
    # Nothing in it says who the person was.
    assert not any(text in str(entries) for text in ("ann@", "Ann"))


async def test_what_was_refused_isnt_recorded(api, db, tokens):
    editor, admin = tokens.user("editor"), tokens.user("admin")
    nobody = f"{USERS}/{ObjectId()}"
    for user in (editor, admin):
        await api.put(nobody, json={"role": "admin"}, headers=user.headers)
        await api.delete(nobody, headers=user.headers)
    await api.post(f"{USERS}/invite", json=INVITE, headers=editor.headers)
    assert await db.audit_log.count_documents({}) == 0


async def test_an_action_stands_when_its_entry_cant_be_stored(
    api, db, tokens, monkeypatch
):
    """The change is made and answered, and the entry is in the service's log."""
    from pymongo.asynchronous.collection import AsyncCollection
    from pymongo.errors import AutoReconnect
    from structlog.testing import capture_logs

    from techlearn_common import audit

    admin = tokens.user("admin")
    person = (
        await db.users.insert_one(
            {
                "username": "ann",
                "email": "ann@example.com",
                "full_name": "Ann",
                "role": "author",
                "is_active": True,
                "created_at": "2026-12-01T00:00:00Z",
            }
        )
    ).inserted_id
    real = AsyncCollection.insert_one

    async def fails_for_the_audit_log(self, *args, **kwargs):
        if self.name == "audit_log":
            raise AutoReconnect("gone")
        return await real(self, *args, **kwargs)

    monkeypatch.setattr(audit, "RETRY_DELAY", 0)
    monkeypatch.setattr(AsyncCollection, "insert_one", fails_for_the_audit_log)
    with capture_logs() as lines:
        r = await api.put(
            f"{USERS}/{person}", json={"role": "editor"}, headers=admin.headers
        )
    assert (r.status_code, r.json()["role"]) == (200, "editor")
    [line] = [x for x in lines if x["event"] == "audit_write_failed"]
    assert (line["action"], line["target_id"], line["actor_id"]) == (
        "user.role_change",
        str(person),
        admin.id,
    )
