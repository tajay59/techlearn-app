"""Access-token checks for every service (TAD RISK-8, RISK-19; ADR-0028).

auth-svc signs the tokens; the other services only check them. A service makes
one `AccessTokenVerifier` with its key, in its own `utils/auth.py`:

    verifier = AccessTokenVerifier(settings.secret_key)
    get_current_user = verifier.current_user

Only access tokens are accepted. A refresh token has the same signature but
`type: "refresh"`, and must never work as a Bearer token (TAD RISK-8).
"""
from collections.abc import Sequence

import jwt
from fastapi import Header, HTTPException, status

ALGORITHM = "HS256"


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


class AccessTokenVerifier:
    """Checks access tokens against one key and a fixed list of algorithms.

    The key and algorithms are given, not read from a service's settings, so a
    later switch to signing with a private key (roadmap P1-7) changes only what
    each service passes in here.
    """

    def __init__(self, key: str, algorithms: Sequence[str] = (ALGORITHM,)):
        if not key:
            raise ValueError("an empty key would let anyone sign tokens")
        if not algorithms or "none" in (a.lower() for a in algorithms):
            raise ValueError("give at least one real signing algorithm")
        self._key = key
        self._algorithms = list(algorithms)

    def decode(self, token: str) -> dict:
        """Return the claims of a valid, unexpired access token, or raise 401."""
        try:
            payload = jwt.decode(
                token,
                self._key,
                algorithms=self._algorithms,
                options={"require": ["exp", "sub"]},
            )
        except jwt.PyJWTError:
            raise _unauthorized("Invalid token")
        if payload.get("type") != "access" or not payload.get("role"):
            raise _unauthorized("Invalid token")
        return payload

    def current_user(self, authorization: str = Header(default=None)) -> tuple[str, str]:
        """FastAPI dependency: `(user_id, role)` from the `Authorization: Bearer` header."""
        if not authorization or not authorization.startswith("Bearer "):
            raise _unauthorized("Missing token")
        payload = self.decode(authorization.split(" ", 1)[1])
        return payload["sub"], payload["role"]


def require_admin(role: str) -> None:
    """Raise 403 unless the caller is an admin."""
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
