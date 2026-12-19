"""Bearer-token check. The same file is copied into every service that checks
tokens (there is no shared package yet: TAD RISK-19), so change all copies.

Only access tokens are accepted. A refresh token has the same signature but
`type: "refresh"`, and must never work as a Bearer token (TAD RISK-8).
"""
import jwt
from fastapi import Header, HTTPException, status
from config import settings

ALGORITHM = "HS256"


def decode_access_token(token: str) -> dict:
    """Return the claims of a valid, unexpired access token, or raise 401."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    if payload.get("type") != "access" or not payload.get("role"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return payload


def get_current_user(authorization: str = Header(default=None)) -> tuple[str, str]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    payload = decode_access_token(authorization.split(" ", 1)[1])
    return payload["sub"], payload["role"]


def require_admin(role: str) -> None:
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
