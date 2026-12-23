"""Redis fixed-window rate limiter.

Uses atomic INCR + EXPIRE so no Lua script is required. The key expires
after `window_seconds`, which naturally resets the counter each window.
"""

from fastapi import Depends, HTTPException, Request

from db.redis import get_redis as _get_redis
from utils.auth import get_current_user


def rate_limiter(max_calls: int, window_seconds: int, name: str | None = None):
    """Return a FastAPI dependency that limits each signed-in user.

    Keyed by the user id from the verified token, never by a request header,
    which the client could change on every call. FastAPI resolves
    get_current_user once per request, so the endpoint reuses the result.

    Calls are counted per path. A route with an ID in its path needs a `name` to
    count them together, else each ID has a limit of its own.
    """

    async def _check(
        request: Request, current_user: tuple[str, str] = Depends(get_current_user)
    ):
        user_id, _ = current_user
        redis = _get_redis()
        # With the method: uploading and listing share a path, not a limit.
        key = f"rl:{request.method}:{name or request.url.path}:{user_id}"
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window_seconds)
        if count > max_calls:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: {max_calls} requests per {window_seconds}s",
                headers={"Retry-After": str(window_seconds)},
            )

    return _check
