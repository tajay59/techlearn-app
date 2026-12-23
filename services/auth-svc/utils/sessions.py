# pyright: strict
"""Sign-in sessions: one record per sign-in in the `sessions` collection (ADR-0030).

The refresh cookie holds `<session ID>.<family secret>.<current secret>`. The
record keeps only hashes of the two secrets:

- the family secret never changes, so it shows that a token was once issued for
  this session. The session ID alone (it is in every access token) can't end or
  use a session;
- the current secret changes at every refresh, in one atomic update that
  expects the old one. Of two refreshes at the same moment only one changes it.

A token with the right family secret and any other secret is an old one being
used again: someone has a copy. The session ends, for the thief and the owner.

One exception. A page reloaded twice, or two tabs, can send the same token
twice, or lose the answer that held its replacement. For GRACE_SECONDS the
token just replaced is answered with the same replacement. It is computed again
from the old secret (HMAC with the session's salt), never stored, and it is the
one token that is valid anyway: no second chain starts.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TypeGuard

import structlog
from fastapi import Request
from pymongo import ReturnDocument

from config import settings
from kafka.producer import publish
from techlearn_common.mongo import Database, Document
from techlearn_common.sessions import end_sessions

log = structlog.get_logger()

GRACE_SECONDS = 30


class SessionRefused(Exception):
    """The refresh token can't be used. The message is safe to show."""


@dataclass(frozen=True)
class SignIn:
    session_id: str
    user_id: str
    refresh_token: str
    max_age: int  # seconds: how long the browser should keep the cookie
    second_factor: bool  # signed in with one (ADR-0031)


def client_ip(request: Request) -> str:
    # X-Real-IP is set by Kong/Nginx and cannot be spoofed by the client.
    # Never use X-Forwarded-For first hop — it is client-controlled.
    return request.headers.get("X-Real-IP") or (
        request.client.host if request.client else ""
    )


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _next_secret(salt: str, current: str) -> str:
    return hmac.new(salt.encode(), current.encode(), hashlib.sha256).hexdigest()


def _idle_limit() -> timedelta:
    return timedelta(days=settings.refresh_token_expire_days)


def _aware(value: datetime) -> datetime:
    # PyMongo returns naive datetimes in UTC.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _max_age(expires_at: datetime, now: datetime) -> int:
    return max(0, int(min(_idle_limit(), _aware(expires_at) - now).total_seconds()))


def _split(token: str | None) -> tuple[str, str, str] | None:
    parts = (token or "").split(".")
    # Anything else, such as the JWT cookies from before session records.
    if len(parts) != 3 or not all(parts) or len(parts[0]) != 32:
        return None
    return parts[0], parts[1], parts[2]


def device(user_agent: str) -> str:
    """ "Firefox on Windows": enough to recognise a session, and less than the
    full User-Agent, which can identify a person."""
    ua = user_agent.lower()
    browser = next(
        (
            name
            for mark, name in (
                ("edg", "Edge"),
                ("opr/", "Opera"),
                ("samsungbrowser", "Samsung Internet"),
                ("firefox", "Firefox"),
                ("fxios", "Firefox"),
                ("chrome", "Chrome"),
                ("crios", "Chrome"),
                ("safari", "Safari"),
            )
            if mark in ua
        ),
        "Other browser",
    )
    system = next(
        (
            name
            for mark, name in (
                ("windows", "Windows"),
                ("android", "Android"),
                ("iphone", "iPhone"),
                ("ipad", "iPad"),
                ("mac os", "macOS"),
                ("cros", "ChromeOS"),
                ("linux", "Linux"),
            )
            if mark in ua
        ),
        "another system",
    )
    return f"{browser} on {system}"


async def start_session(
    db: Database, user_id: str, request: Request, second_factor: bool = False
) -> SignIn:
    """Record a sign-in and return its first refresh token."""
    now = datetime.now(UTC)
    session_id, family, current = (
        secrets.token_hex(16),
        secrets.token_urlsafe(24),
        secrets.token_urlsafe(32),
    )
    expires_at = now + timedelta(days=settings.session_max_days)
    await db.sessions.insert_one(
        {
            "_id": session_id,
            "user_id": user_id,
            "family_hash": _hash(family),
            "token_hash": _hash(current),
            "previous_hash": None,
            "rotation_salt": secrets.token_hex(32),
            "created_at": now,
            "last_used": now,
            "expires_at": expires_at,
            "device": device(request.headers.get("user-agent", "")),
            "second_factor": second_factor,
            "ended_at": None,
            "end_reason": None,
        }
    )
    log.info(
        "session_created",
        user_id=user_id,
        session_id=session_id,
        second_factor=second_factor,
        address=client_ip(request),
    )
    return SignIn(
        session_id,
        user_id,
        f"{session_id}.{family}.{current}",
        _max_age(expires_at, now),
        second_factor,
    )


def _live(doc: Document | None, now: datetime) -> TypeGuard[Document]:
    return bool(
        doc
        and doc["ended_at"] is None
        and _aware(doc["expires_at"]) > now
        and _aware(doc["last_used"]) > now - _idle_limit()
    )


def _second_factor(doc: Document) -> bool:
    return doc.get("second_factor") is True  # missing in sessions from before ADR-0031


async def rotate_session(db: Database, token: str | None, request: Request) -> SignIn:
    """Exchange a refresh token for the next one, or raise SessionRefused."""
    parts = _split(token)
    if not parts:
        raise SessionRefused("Invalid token")
    session_id, family, current = parts
    now = datetime.now(UTC)

    doc = await db.sessions.find_one({"_id": session_id})
    if not doc or not hmac.compare_digest(doc["family_hash"], _hash(family)):
        raise SessionRefused("Invalid token")
    if not _live(doc, now):
        raise SessionRefused("Session ended")

    following = _next_secret(doc["rotation_salt"], current)
    renewed = f"{session_id}.{family}.{following}"
    # Everything that must still hold is in the filter: a refresh that lost the
    # race, or came after the session ended, changes nothing.
    rotated = await db.sessions.find_one_and_update(
        {"_id": session_id, "token_hash": _hash(current), "ended_at": None},
        {
            "$set": {
                "token_hash": _hash(following),
                "previous_hash": _hash(current),
                "last_used": now,
            }
        },
        return_document=ReturnDocument.AFTER,
    )
    if rotated:
        log.info(
            "session_refreshed",
            user_id=doc["user_id"],
            session_id=session_id,
            address=client_ip(request),
        )
        return SignIn(
            session_id,
            doc["user_id"],
            renewed,
            _max_age(doc["expires_at"], now),
            _second_factor(doc),
        )

    # Not the current token. Read again: the refresh that won may be newer
    # than the first read.
    doc = await db.sessions.find_one({"_id": session_id})
    if not _live(doc, now):
        raise SessionRefused("Session ended")
    just_replaced = doc["previous_hash"] == _hash(current) and now - _aware(
        doc["last_used"]
    ) < timedelta(seconds=GRACE_SECONDS)
    if just_replaced and doc["token_hash"] == _hash(following):
        return SignIn(
            session_id,
            doc["user_id"],
            renewed,
            _max_age(doc["expires_at"], now),
            _second_factor(doc),
        )

    await end_sessions(db, publish, doc["user_id"], "replayed", session_id)
    log.warning(
        "refresh_token_replayed",
        user_id=doc["user_id"],
        session_id=session_id,
        address=client_ip(request),
    )
    raise SessionRefused("Session ended")


async def sign_out(db: Database, token: str | None, request: Request) -> None:
    """End the session that a refresh token belongs to, also with a token that
    was just replaced: a tab may sign out with it."""
    parts = _split(token)
    if not parts:
        return
    doc = await db.sessions.find_one({"_id": parts[0]})
    if not doc or not hmac.compare_digest(doc["family_hash"], _hash(parts[1])):
        return
    await end_sessions(db, publish, doc["user_id"], "signed_out", doc["_id"])
    log.info(
        "session_ended",
        user_id=doc["user_id"],
        session_id=doc["_id"],
        reason="signed_out",
        address=client_ip(request),
    )


async def end_session(
    db: Database, user_id: str, session_id: str, reason: str, request: Request
) -> None:
    await end_sessions(db, publish, user_id, reason, session_id)
    log.info(
        "session_ended",
        user_id=user_id,
        session_id=session_id,
        reason=reason,
        address=client_ip(request),
    )


async def end_other_sessions(
    db: Database, user_id: str, keep: str | None, reason: str, request: Request
) -> None:
    """End all but one, each by itself, so the kept one's WebSockets stay open."""
    open_sessions = await db.sessions.find(
        {"user_id": user_id, "ended_at": None}, {"_id": 1}
    ).to_list(None)
    for doc in open_sessions:
        if doc["_id"] != keep:
            await end_session(db, user_id, doc["_id"], reason, request)


async def end_all_sessions(
    db: Database, user_id: str, reason: str, request: Request
) -> int:
    ended = await end_sessions(db, publish, user_id, reason)
    log.info(
        "sessions_ended",
        user_id=user_id,
        reason=reason,
        count=ended,
        address=client_ip(request),
    )
    return ended
