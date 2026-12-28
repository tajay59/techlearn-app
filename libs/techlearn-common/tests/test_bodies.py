"""Large requests need a sign-in before they are read (techlearn_common.bodies)."""

import asyncio

import pytest
from fastapi import FastAPI, HTTPException, Request

httpx = pytest.importorskip("httpx")

from techlearn_common.bodies import FREE_BYTES, LargeBodiesNeedSignIn  # noqa: E402
from techlearn_common.problems import add_problem_details  # noqa: E402


def check(token: str) -> None:
    if token != "good":
        raise HTTPException(401, "Invalid token")


def post(content, token=None):
    app = FastAPI()
    app.add_middleware(LargeBodiesNeedSignIn, check=check)
    add_problem_details(app)
    read = []

    @app.post("/")
    async def take(request: Request):
        read.append(len(await request.body()))

    async def go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            return await c.post("/", content=content, headers=headers)

    return asyncio.run(go()), read


async def pieces():
    for _ in range(3):
        yield b"x" * 1000


@pytest.mark.parametrize("token", [None, "bad"])
@pytest.mark.parametrize("chunked", [False, True])
def test_a_large_body_is_refused_unread_without_a_sign_in(token, chunked):
    r, read = post(pieces() if chunked else b"x" * (FREE_BYTES + 1), token)
    assert (r.status_code, read) == (401, [])
    assert r.headers["content-type"] == "application/problem+json"
    assert r.json()["type"].endswith("/unauthenticated")


def test_a_large_body_passes_with_one():
    r, read = post(b"x" * (FREE_BYTES + 1), "good")
    assert (r.status_code, read) == (200, [FREE_BYTES + 1])


@pytest.mark.parametrize("content", [b"", b"x" * FREE_BYTES])
def test_the_route_decides_about_a_small_one(content):
    r, read = post(content)
    assert (r.status_code, read) == (200, [len(content)])
