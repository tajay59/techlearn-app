"""The brokers an admin manages, and the topics in use, on a real database."""

import pytest
from bson import ObjectId

from db.redis import get_redis
from services import subscriber
from services.crypto import decrypt

pytestmark = pytest.mark.asyncio

BROKERS = "/api/v1/mqtt/brokers"
# At a public address, as Security SC-11 asks, and off, so nothing connects to it.
LAB = {"name": "Lab", "url": "mqtts://1.1.1.1:8883", "active": False}


@pytest.fixture
def admin(tokens):
    return tokens.user("admin").headers


async def test_the_app_is_healthy(api):
    r = await api.get("/api/v1/health")
    assert (r.status_code, r.json()) == (
        200,
        {
            "service": "mqtt-svc",
            "status": "ok",
            "checks": {"mongodb": "ok", "redis": "ok"},
        },
    )


async def test_an_admin_adds_changes_and_deletes_a_broker(api, db, admin):
    r = await api.post(
        BROKERS, json=LAB | {"username": "lab", "password": "pa55"}, headers=admin
    )
    assert r.status_code == 201, r.text
    broker = r.json()
    assert broker["name"] == "Lab"
    assert "password" not in str(broker)
    stored = await db.mqtt_brokers.find_one({"_id": ObjectId(broker["id"])})
    assert decrypt(stored["password_encrypted"]) == "pa55"

    r = await api.put(
        f"{BROKERS}/{broker['id']}", json={"name": "Lab 2"}, headers=admin
    )
    assert (r.status_code, r.json()["name"]) == (200, "Lab 2")
    assert r.json()["url"] == LAB["url"]

    r = await api.delete(f"{BROKERS}/{broker['id']}", headers=admin)
    assert r.status_code == 204
    assert await db.mqtt_brokers.count_documents({}) == 0


async def test_a_broker_that_does_not_exist_is_404(api, admin):
    address = f"{BROKERS}/{ObjectId()}"
    assert (
        await api.put(address, json={"name": "x"}, headers=admin)
    ).status_code == 404
    assert (await api.delete(address, headers=admin)).status_code == 404


async def test_brokers_are_listed_oldest_first_with_their_state(api, admin):
    for name in ("First", "Second"):
        r = await api.post(BROKERS, json=LAB | {"name": name}, headers=admin)
        assert r.status_code == 201, r.text
    r = await api.get(BROKERS, headers=admin)
    assert r.json()["meta"]["total"] == 2
    assert [b["name"] for b in r.json()["data"]] == ["First", "Second"]
    r = await api.get(f"{BROKERS}/bridges/state", headers=admin)
    assert [(b["name"], b["state"]) for b in r.json()] == [
        ("First", "disconnected"),
        ("Second", "disconnected"),
    ]


def page(topic):
    block = {"type": "mqtt_value", "props": {"brokerId": "b1", "topic": topic}}
    return {"layout": [block]}


async def test_topics_in_use_come_from_the_latest_and_the_published_versions(api, db):
    """The subscriber's own queries, among them an aggregation."""
    tutorial, archived = ObjectId(), ObjectId()
    versions = await db.versions.insert_many(
        [
            {"tutorial_id": tutorial, "version_number": 1, "page_tree": page("shown")},
            {"tutorial_id": tutorial, "version_number": 2, "page_tree": page("old")},
            {"tutorial_id": tutorial, "version_number": 3, "page_tree": page("newest")},
            {"tutorial_id": archived, "version_number": 1, "page_tree": page("gone")},
        ]
    )
    await db.tutorials.insert_many(
        [
            {
                "_id": tutorial,
                "status": "published",
                "published_version_id": versions.inserted_ids[0],
            },
            {"_id": archived, "status": "archived"},
        ]
    )
    wanted = await subscriber.topics_in_use(db, get_redis())
    assert wanted == {"b1": {"shown", "newest"}}


async def test_an_id_that_isnt_well_formed_names_no_broker(api, admin):
    bad = f"{BROKERS}/not-an-id"
    answers = [
        await api.put(bad, json={"name": "Lab"}, headers=admin),
        await api.delete(bad, headers=admin),
        await api.post(f"{bad}/test", headers=admin),
    ]
    assert [r.status_code for r in answers] == [404, 404, 404]


async def test_changes_to_brokers_are_recorded_without_their_passwords(api, db, tokens):
    """The audit log (Data Schema 5.18)."""
    admin = tokens.user("admin")
    secret = {"username": "lab", "password": "pa55"}
    r = await api.post(BROKERS, json=LAB | secret, headers=admin.headers)
    url = f"{BROKERS}/{r.json()['id']}"
    for change in (LAB, LAB | {"name": "Lab 2", "password": "new-pa55"}):
        r = await api.put(url, json=change, headers=admin.headers)
        assert r.status_code == 200, r.text
    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    # Refused, or nothing there: nothing to record.
    await api.delete(url, headers=admin.headers)
    await api.post(BROKERS, json=LAB, headers=tokens.user("editor").headers)

    entries = await db.audit_log.find().sort("_id").to_list()
    assert [(e["action"], e["details"]) for e in entries] == [
        ("broker.create", {"name": "Lab"}),
        ("broker.update", {"name": "Lab 2", "changed_fields": ["name", "password"]}),
        ("broker.delete", {"name": "Lab 2"}),
    ]
    assert {e["actor_id"] for e in entries} == {ObjectId(admin.id)}
    assert {e["target_id"] for e in entries} == {url.rpartition("/")[2]}
    assert "pa55" not in str(entries)


async def test_the_form_gets_how_a_bridge_connects_and_can_clear_its_user(
    api, db, admin
):
    connects = {"username": "lab", "qos_default": 2, "reconnect_delay_ms": 9000}
    broker = (await api.post(BROKERS, json=LAB | connects, headers=admin)).json()
    [state] = (await api.get(f"{BROKERS}/bridges/state", headers=admin)).json()
    assert {k: state[k] for k in connects} == connects
    assert "password" not in str(state)

    r = await api.put(f"{BROKERS}/{broker['id']}", json={"username": ""}, headers=admin)
    assert (r.status_code, r.json()["username"]) == (200, None)
    stored = await db.mqtt_brokers.find_one({"_id": ObjectId(broker["id"])})
    assert stored["username"] is None
