# pyright: strict
"""The access tokens this service signs (ADR-0029). Refresh tokens are not JWTs:
they belong to a session record (utils/sessions.py).

Access tokens are signed with the Ed25519 private key that only auth-svc
holds, and name it in the `kid` header. The other services check them with the
public key (techlearn_common.auth).
"""

from datetime import UTC, datetime, timedelta

import jwt

from config import settings
from models.auth import TokenResponse
from techlearn_common.auth import ALGORITHM, account_role, key_id, load_private_key

ISSUER = "techlearn-jwt"

_signing_key = load_private_key(settings.token_signing_key)
_headers = {"kid": key_id(_signing_key)}


def create_access_token(user_id: str, role: str, session_id: str) -> str:
    claims = {
        "sub": user_id,
        "role": account_role(role),
        "sid": session_id,
        "type": "access",
        "iss": ISSUER,
        "exp": datetime.now(UTC)
        + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(claims, _signing_key, algorithm=ALGORITHM, headers=_headers)


def token_response(user_id: str, role: str, session_id: str) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user_id, role, session_id),
        token_type="bearer",  # noqa: S106 - the OAuth token type, not a secret
        expires_in=settings.access_token_expire_minutes * 60,
    )
