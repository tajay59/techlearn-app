"""Notes to an account's owner (topic email.account_notice): a sign-up with
their address (Security model SD-11), and many failed sign-ins (SC-2). Each
links to sign-in and password reset, and carries no code."""
import asyncio

import pytest


@pytest.fixture
def sent(monkeypatch):
    import handlers
    out = []

    async def send_email(subject, to, html, plain):
        out.append((subject, to, html, plain))

    monkeypatch.setattr(handlers, "send_email", send_email)
    return out


@pytest.mark.parametrize("kind,words", [
    ("account_exists", "already have"),
    ("failed_sign_ins", "failed sign-ins"),
])
def test_account_notice(sent, kind, words):
    import handlers
    log = asyncio.run(handlers.handle_account_notice({"email": "owner@example.com", "kind": kind}))
    assert log == {"type": kind, "to": "owner@example.com"}
    [(subject, to, html, plain)] = sent
    assert to == "owner@example.com" and words in subject
    for body in (html, plain):
        assert "/login" in body and "/forgot-password" in body


def test_unknown_kind_fails_so_the_event_is_kept(sent):
    import handlers
    with pytest.raises(ValueError):
        asyncio.run(handlers.handle_account_notice({"email": "owner@example.com", "kind": "other"}))
    assert sent == []


def test_topic_is_consumed():
    import handlers
    from kafka import consumer
    assert "email.account_notice" in consumer.TOPICS
    assert consumer._HANDLER_MAP["email.account_notice"] is handlers.handle_account_notice
