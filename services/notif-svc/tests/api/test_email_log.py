"""What email_logs keeps of an e-mail (DATA_SCHEMA 5.16, D-4), with a real
MongoDB: its type, recipient and outcome, never its content."""

import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.asyncio

TO = "ann@example.com"
MIGRATION = (
    Path(__file__).parents[4] / "scripts" / "migrations" / "0005-email-log-payload.py"
)
EMAILS = [
    ("email.otp", {"otp": "123456", "type": "registration"}, "otp_registration"),
    ("email.otp", {"otp": "123456", "type": "password_reset"}, "otp_password_reset"),
    ("email.user_invited", {"invite_token": "t0k"}, "user_invited"),
    ("email.account_notice", {"kind": "failed_sign_ins"}, "failed_sign_ins"),
]


@pytest.mark.parametrize("works", [True, False])
@pytest.mark.parametrize(("topic", "payload", "kind"), EMAILS)
async def test_the_type_is_known_whatever_becomes_of_the_email(
    db, monkeypatch, topic, payload, kind, works
):
    import handlers
    import kafka.consumer as consumer

    during = []

    async def send_email(*_args):
        during.append(await db.email_logs.find_one({}, {"_id": 0, "created_at": 0}))
        if not works:
            raise OSError("no mail server")

    monkeypatch.setattr(handlers, "send_email", send_email)
    monkeypatch.setattr(consumer, "get_db", lambda: db)
    await db.users.insert_one({"email": TO})
    sending = consumer._process(topic, {**payload, "email": TO})
    if works:
        await sending
    else:
        with pytest.raises(OSError):
            await sending
    record = {"topic": topic, "type": kind, "to": TO, "error": None, "sent_at": None}
    assert during == [{**record, "status": "pending"}]
    [log] = await db.email_logs.find().to_list()
    assert (log["type"], log["status"]) == (kind, "sent" if works else "error")
    assert set(log) == {*record, "_id", "status", "created_at"}


async def test_the_migration_removes_the_content_of_old_records(db, capsys):
    old = {"to": TO, "status": "sent", "payload": {"otp": "123456"}}
    await db.email_logs.insert_many([old, {"to": TO, "status": "sent"}])
    spec = importlib.util.spec_from_file_location("migration_0005", MIGRATION)
    assert spec and spec.loader
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)

    assert migration.main([]) == 0
    out = capsys.readouterr().out
    assert "1 e-mail record(s)" in out and "Nothing changed" in out
    assert await db.email_logs.count_documents({"payload.otp": "123456"}) == 1

    assert migration.main(["--apply"]) == 0
    assert "removed the content of 1" in capsys.readouterr().out
    logs = await db.email_logs.find({}, {"_id": 0}).to_list()
    assert logs == [{"to": TO, "status": "sent"}] * 2
    assert await db.schema_migrations.find_one({"_id": "0005-email-log-payload"})
