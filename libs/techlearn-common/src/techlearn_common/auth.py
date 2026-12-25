# pyright: strict
"""Access-token checks for every service (TAD RISK-8, RISK-19; ADR-0028, ADR-0029).

auth-svc signs access tokens with an Ed25519 private key (EdDSA) that only it
holds. The other services check them with the public keys, which can't sign. A
service makes one `AccessTokenVerifier` with the public keys, in its own
`utils/auth.py`:

    verifier = AccessTokenVerifier(settings.token_public_keys)
    get_current_user = verifier.current_user

Keys are written as base64url of the 32 raw key bytes, one line each, so they
fit in an environment variable (`scripts/ops/gen-token-keys.sh` makes a pair).
Every token names its key in the `kid` header; the key ID is computed from the
public key (`key_id`), so nothing else has to be configured. Several public
keys can be given, comma-separated: during a key change the old and the new one
are both accepted (ADR-0029).

Only EdDSA is accepted. A token signed with HS256 (or any other algorithm, or
none) is refused, whatever key it names: a public key must never be usable as
an HMAC secret. Only access tokens are accepted; a token of another `type` must
never work as a Bearer token (TAD RISK-8).
"""

import base64
import hashlib
from collections.abc import Iterable
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi import Header, HTTPException, status

ALGORITHM = "EdDSA"

# The claims of a token, by name. Only `sub`, `role`, `type` and `exp` are sure
# to be there (see `decode`).
Claims = dict[str, Any]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


def _b64decode(value: str) -> bytes:
    value = value.strip()
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def load_public_key(value: str) -> Ed25519PublicKey:
    """An Ed25519 public key from base64url of its 32 raw bytes."""
    try:
        raw = _b64decode(value)
    except ValueError as exc:
        raise ValueError("a public key must be base64url text") from exc
    if len(raw) != 32:
        raise ValueError("a public key must be 32 bytes (base64url, 43 characters)")
    return Ed25519PublicKey.from_public_bytes(raw)


def load_private_key(value: str) -> Ed25519PrivateKey:
    """An Ed25519 private key from base64url of its 32 raw bytes (the seed)."""
    try:
        raw = _b64decode(value)
    except ValueError as exc:
        raise ValueError("the signing key must be base64url text") from exc
    if len(raw) != 32:
        raise ValueError("the signing key must be 32 bytes (base64url, 43 characters)")
    return Ed25519PrivateKey.from_private_bytes(raw)


def public_key_text(key: Ed25519PublicKey | Ed25519PrivateKey) -> str:
    """The public key, as base64url of its 32 raw bytes."""
    if isinstance(key, Ed25519PrivateKey):
        key = key.public_key()
    return _b64encode(key.public_bytes(Encoding.Raw, PublicFormat.Raw))


def key_id(key: Ed25519PublicKey | Ed25519PrivateKey) -> str:
    """The key ID of a key pair: the first 16 characters of the base64url
    SHA-256 of the raw public key. The same on every service, computed, never
    configured."""
    raw = _b64decode(public_key_text(key))
    return _b64encode(hashlib.sha256(raw).digest())[:16]


def _split(keys: str | Iterable[str]) -> list[str]:
    if isinstance(keys, str):
        keys = keys.split(",")
    return [k.strip() for k in keys if k and k.strip()]


class AccessTokenVerifier:
    """Checks access tokens: EdDSA only, against the public keys given.

    The keys are given, not read from a service's settings, so tests and every
    service build it the same way.
    """

    def __init__(self, public_keys: str | Iterable[str]):
        values = _split(public_keys)
        if not values:
            raise ValueError("give at least one public key (TOKEN_PUBLIC_KEYS)")
        self._keys: dict[str, Ed25519PublicKey] = {}
        for value in values:
            key = load_public_key(value)
            self._keys[key_id(key)] = key

    @property
    def key_ids(self) -> list[str]:
        return list(self._keys)

    def decode(self, token: str) -> Claims:
        """Return the claims of a valid, unexpired access token, or raise 401."""
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise _unauthorized("Invalid token") from exc
        # Checked before any key is used: an HS256 token "signed" with a
        # public key must never reach a verifier (algorithm confusion).
        if header.get("alg") != ALGORITHM:
            raise _unauthorized("Invalid token")
        key = self._keys.get(header.get("kid") or "")
        if key is None:
            raise _unauthorized("Invalid token")
        try:
            payload = jwt.decode(
                token,
                key,
                algorithms=[ALGORITHM],
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise _unauthorized("Invalid token") from exc
        if payload.get("type") != "access" or not payload.get("role"):
            raise _unauthorized("Invalid token")
        return payload

    def _bearer(self, authorization: str | None) -> Claims:
        if not authorization or not authorization.startswith("Bearer "):
            raise _unauthorized("Missing token")
        return self.decode(authorization.split(" ", 1)[1])

    def current_user(
        self, authorization: str = Header(default=None)
    ) -> tuple[str, str]:
        """FastAPI dependency: `(user_id, role)` from the `Authorization: Bearer` header."""
        payload = self._bearer(authorization)
        return payload["sub"], payload["role"]

    def current_claims(self, authorization: str = Header(default=None)) -> Claims:
        """FastAPI dependency: every claim of the Bearer token, including the
        session ID `sid` (ADR-0030)."""
        return self._bearer(authorization)


def account_role(stored: str) -> str:
    """The role of an account, from what is stored. Everyone who signed up used
    to get `student`, which is `viewer` by another name (PRD ACC-9). Older
    accounts keep it until scripts/migrations/0010-reader-role.py has run, and
    the previous release still gives it."""
    return "viewer" if stored == "student" else stored


def require_admin(role: str) -> None:
    """Raise 403 unless the caller is an admin."""
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
