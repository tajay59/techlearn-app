# pyright: strict
"""Large request bodies only from people who are signed in.

FastAPI reads and parses a request's body before the route's own dependencies
run, so a route that refuses a stranger has already done the work. This checks
the token of a large request first. The body of a refused one is received and
dropped, piece by piece, so the caller still gets the 401 its client expects.

nginx sets the upper limits (nginx/nginx.conf, `location ^~ /api/`).
"""

from collections.abc import Callable

from fastapi import HTTPException
from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from techlearn_common.problems import http_problem

# More than any request takes that needs no account.
FREE_BYTES = 64 * 1024


def _is_large(headers: Headers) -> bool:
    length = headers.get("content-length", "")
    if length.isdecimal():
        return int(length) > FREE_BYTES
    return "transfer-encoding" in headers


class LargeBodiesNeedSignIn:
    """`check` raises HTTPException for a token that isn't valid:
    `AccessTokenVerifier.decode`. Add it before SecurityHeadersMiddleware, so
    that the refusal has those headers too."""

    def __init__(self, app: ASGIApp, check: Callable[[str], object]):
        self.app = app
        self.check = check

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        if not _is_large(headers):
            return await self.app(scope, receive, send)
        try:
            self.check(headers.get("authorization", "").removeprefix("Bearer "))
        except HTTPException as refusal:
            more = True
            while more:
                message = await receive()
                more = message["type"] == "http.request" and message.get(
                    "more_body", False
                )
            answer = await http_problem(Request(scope), refusal)
            return await answer(scope, receive, send)
        return await self.app(scope, receive, send)
