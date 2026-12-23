"""The security headers and the health endpoint (techlearn_common.web).

These pin what the copies in each `main.py` answered. With TL_IMPL=service, run
from a service's folder, they ask that service's app, with its databases not
connected; the tests of the package's own rules then run too.
"""

import asyncio
import importlib
import os
from pathlib import Path

import pytest
from fastapi import FastAPI

httpx = pytest.importorskip("httpx")

from techlearn_common.web import SecurityHeadersMiddleware, add_health  # noqa: E402

SERVICE = os.environ.get("TL_IMPL") == "service"
HEALTH = "/api/v1/health"

HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "x-xss-protection": "1; mode=block",
    "referrer-policy": "strict-origin-when-cross-origin",
    "permissions-policy": "geolocation=(), microphone=(), camera=()",
}
HSTS = "max-age=31536000; includeSubDomains"

# What each service's health answer names (docs/api, "Health").
REDIS_TOO = ["mongodb", "redis"]
SERVICE_CHECKS = {
    "asset-svc": REDIS_TOO,
    "auth-svc": REDIS_TOO,
    "mqtt-svc": REDIS_TOO,
    "notif-svc": ["mongodb"],
    "search-svc": ["mongodb"],
    "settings-svc": REDIS_TOO,
    "shop-svc": REDIS_TOO,
    "tutorial-svc": ["mongodb", "redis", "redis_cache"],
    "user-svc": ["mongodb"],
}


def get(app, path, scheme="http"):
    async def go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url=f"{scheme}://test"
        ) as client:
            return await client.get(path)

    return asyncio.run(go())


async def passes():
    return True


async def fails():
    raise RuntimeError("the address of a database")


def make_app(**checks):
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)
    add_health(app, "thing-svc", checks)
    return app


@pytest.fixture
def app():
    if SERVICE:
        return importlib.import_module("main").app
    return make_app(mongodb=fails)


@pytest.mark.parametrize("path", [HEALTH, "/no-such-page"])
def test_every_answer_carries_the_security_headers(app, path):
    r = get(app, path)
    assert {k: r.headers.get(k) for k in HEADERS} == HEADERS
    assert "strict-transport-security" not in r.headers


def test_hsts_is_sent_over_https_only(app):
    r = get(app, HEALTH, scheme="https")
    assert r.headers["strict-transport-security"] == HSTS
    assert {k: r.headers.get(k) for k in HEADERS} == HEADERS


def test_health_is_200_while_every_check_passes():
    r = get(make_app(mongodb=passes, redis=passes), HEALTH)
    assert r.status_code == 200
    assert r.json() == {
        "service": "thing-svc",
        "status": "ok",
        "checks": {"mongodb": "ok", "redis": "ok"},
    }


def test_health_is_503_and_names_the_check_that_fails_but_not_why():
    r = get(make_app(mongodb=passes, redis=fails), HEALTH)
    assert r.status_code == 503
    assert r.json() == {
        "service": "thing-svc",
        "status": "degraded",
        "checks": {"mongodb": "ok", "redis": "error"},
    }


@pytest.mark.skipif(not SERVICE, reason="run from a service's folder")
def test_the_services_health_answer_names_it_and_its_databases(app):
    """Nothing is connected here, so every check fails."""
    name = Path.cwd().name
    r = get(app, HEALTH)
    assert r.status_code == 503
    assert r.json() == {
        "service": name,
        "status": "degraded",
        "checks": dict.fromkeys(SERVICE_CHECKS[name], "error"),
    }
