"""The tokens this service signs (ADR-0029).

Access tokens are signed with the Ed25519 private key that only auth-svc
holds, and name it in the `kid` header. The other services check them with the
public key (techlearn_common.auth).
"""
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from config import settings
from techlearn_common.auth import ALGORITHM, key_id, load_private_key
from utils.auth import verifier

ISSUER = "techlearn-jwt"

_signing_key = load_private_key(settings.token_signing_key)
_headers = {"kid": key_id(_signing_key)}


def _sign(claims: dict, lifetime: timedelta) -> str:
    payload = {**claims, "iss": ISSUER, "exp": datetime.now(timezone.utc) + lifetime}
    return jwt.encode(payload, _signing_key, algorithm=ALGORITHM, headers=_headers)


def create_access_token(data: dict) -> str:
    return _sign({**data, "type": "access"}, timedelta(minutes=settings.access_token_expire_minutes))


def create_refresh_token(data: dict) -> str:
    # jti: unique per token. Without it two refreshes in the same second made
    # the same token, and retiring the old one then retired the new one.
    return _sign({**data, "type": "refresh", "jti": uuid.uuid4().hex},
                 timedelta(days=settings.refresh_token_expire_days))


def decode_token(token: str) -> dict:
    """The claims of an unexpired token this service signed, access or refresh."""
    return verifier.decode_signed(token)
