"""The cookies that carry a session.

``refresh_token`` is the session itself, unreadable from scripts. ``tl_signed_in``
holds only "1": it tells the web app there is a session worth restoring, so a
visitor who has never signed in isn't sent to /auth/refresh (and a 401) on every
page load. Both are set together and removed together: at sign-out, and when a
refresh is refused, which means the session is over (utils/sessions.py). Two tabs
refreshing at once both succeed, so neither removes the other's session.
"""

from fastapi import Response

SIGNED_IN_FLAG = "tl_signed_in"


def set_session_cookies(response: Response, refresh_token: str, max_age: int) -> None:
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="strict",
        secure=True,
        max_age=max_age,
    )
    response.set_cookie(
        key=SIGNED_IN_FLAG,
        value="1",
        httponly=False,
        samesite="strict",
        secure=True,
        max_age=max_age,
    )


def clear_session_cookies(response: Response) -> None:
    response.delete_cookie("refresh_token")
    response.delete_cookie(SIGNED_IN_FLAG, samesite="strict", secure=True)
