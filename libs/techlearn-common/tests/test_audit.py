"""The audit log's writer (Data Schema 5.18): one entry for each action, and
never an action missing in silence. The services' API tests check their own
entries against a real MongoDB."""

import asyncio
import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, get_args

import pytest

pytest.importorskip("pymongo")

from bson import ObjectId
from pymongo.errors import AutoReconnect, DuplicateKeyError
from structlog.testing import capture_logs

from techlearn_common import audit

ADMIN = (str(ObjectId()), "admin")


class Collection:
    """Stands in for `audit_log`. Each insert takes the next of `outcomes`: an
    exception to raise, or None to store the entry."""

    def __init__(self, *outcomes: BaseException | None):
        self.outcomes = list(outcomes)
        self.stored: list[dict[str, Any]] = []
        self.tries = 0

    def _insert(self, entry: dict[str, Any]) -> None:
        self.tries += 1
        outcome = self.outcomes.pop(0) if self.outcomes else None
        if outcome is not None:
            raise outcome
        self.stored.append(entry)


class Waiting(Collection):
    async def insert_one(self, entry: dict[str, Any]) -> None:
        self._insert(entry)


class Blocking(Collection):
    def insert_one(self, entry: dict[str, Any]) -> None:
        self._insert(entry)


def database(audit_log: Any) -> Any:
    return SimpleNamespace(audit_log=audit_log)


@pytest.fixture(params=["service", "celery"])
def write(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch):
    """Record through either writer: `write(outcomes, *args, **details)`."""
    monkeypatch.setattr(audit, "RETRY_DELAY", 0)

    def run(outcomes: list[Any], *args: Any, **details: Any) -> Collection:
        if request.param == "service":
            log = Waiting(*outcomes)
            db = database(log)
            asyncio.run(audit.record(db, *args, **details))
        else:
            log = Blocking(*outcomes)
            audit.record_sync(database(log), *args, **details)
        return log

    return run


def test_an_entry_says_who_did_what_to_what_and_when(write: Any):
    target = ObjectId()
    before = datetime.now(UTC)
    log = write(
        [],
        ADMIN,
        "user.role_change",
        target,
        role_from="author",
        role_to="editor",
    )
    [entry] = log.stored
    assert before <= entry.pop("at") <= datetime.now(UTC)
    assert isinstance(entry.pop("_id"), ObjectId)
    assert entry == {
        "actor_id": ObjectId(ADMIN[0]),
        "actor_role": "admin",
        "action": "user.role_change",
        "target_type": "user",
        "target_id": str(target),
        "details": {"role_from": "author", "role_to": "editor"},
    }


def test_the_systems_own_work_has_no_actor(write: Any):
    [entry] = write([], None, "asset.purge", "a1").stored
    assert (entry["actor_id"], entry["actor_role"]) == (None, "system")
    assert "details" not in entry


def test_changed_fields_are_names_once_each_in_order(write: Any):
    fields = ["url", "password", "url"]
    [entry] = write([], ADMIN, "broker.update", "b1", changed_fields=fields).stored
    assert entry["details"] == {"changed_fields": ["password", "url"]}


def test_changed_fields_leaves_out_what_was_sent_back_unchanged():
    before = {"name": "Lab", "url": "mqtts://a", "active": True}
    after = {"name": "Lab", "url": "mqtts://b", "qos": 1, "updated_at": 1}
    assert audit.changed_fields(before, after) == ["url", "qos"]
    assert audit.changed_fields({}, {"text": "#000"}, "theme.") == ["theme.text"]


def test_every_action_has_a_known_kind_of_target(write: Any):
    kinds = {
        write([], ADMIN, action, "x").stored[0]["target_type"]
        for action in get_args(audit.Action)
    }
    assert kinds == set(get_args(audit.TargetType))


def test_a_failed_write_is_tried_again_and_stored_once(write: Any):
    log = write([AutoReconnect("gone"), None], ADMIN, "tutorial.publish", "t1")
    assert (log.tries, len(log.stored)) == (2, 1)
    # The first try was stored after all, and only its answer was lost.
    log = write(
        [AutoReconnect("gone"), DuplicateKeyError("")], ADMIN, "theme.update", "p"
    )
    assert (log.tries, log.stored) == (2, [])


def test_an_entry_that_cant_be_stored_is_kept_whole_in_the_log(write: Any):
    with capture_logs() as lines:
        log = write(
            [AutoReconnect("gone")] * audit.TRIES,
            ADMIN,
            "tutorial.delete",
            "t1",
            name="Ohm's law",
        )
    assert (log.tries, log.stored) == (audit.TRIES, [])
    [line] = lines
    assert (line["event"], line["log_level"]) == ("audit_write_failed", "error")
    assert ObjectId.is_valid(line["audit_id"])
    assert datetime.fromisoformat(line["at"]).tzinfo
    assert {k: line[k] for k in ("actor_id", "actor_role", "action", "target_id")} == {
        "actor_id": ADMIN[0],
        "actor_role": "admin",
        "action": "tutorial.delete",
        "target_id": "t1",
    }
    assert line["details"] == {"name": "Ohm's law"}
    json.dumps(line)  # as the log writes it


def test_a_database_that_doesnt_answer_doesnt_hold_the_request(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(audit, "TRY_SECONDS", 0.01)
    monkeypatch.setattr(audit, "RETRY_DELAY", 0)

    class Silent:
        async def insert_one(self, entry: Any) -> None:
            await asyncio.sleep(60)

    async def run() -> None:
        await asyncio.wait_for(
            audit.record(database(Silent()), ADMIN, "theme.update", "p"),
            5,
        )

    with capture_logs() as lines:
        asyncio.run(run())
    assert [line["event"] for line in lines] == ["audit_write_failed"]


def test_an_entry_cut_off_by_a_shutdown_is_kept_in_the_log():
    async def run() -> None:
        started = asyncio.Event()

        class Silent:
            async def insert_one(self, entry: Any) -> None:
                started.set()
                await asyncio.sleep(60)

        db = database(Silent())
        task = asyncio.create_task(audit.record(db, ADMIN, "user.delete", "u1"))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    with capture_logs() as lines:
        asyncio.run(run())
    assert [(x["event"], x["action"]) for x in lines] == [
        ("audit_write_failed", "user.delete")
    ]
