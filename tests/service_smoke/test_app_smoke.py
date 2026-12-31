"""
Catches the failures that otherwise only show up when a container starts:
missing dependencies, import errors, broken Pydantic models, bad route
signatures, clashing routes and a missing health endpoint.
"""

import importlib
import os
from collections import Counter
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute

SERVICE = Path.cwd().name


def test_run_from_service_directory():
    assert Path("main.py").is_file(), (
        "Run from the service directory: cd services/<name> && "
        "python -m pytest ../../tests/service_smoke"
    )


@pytest.fixture(scope="module")
def app() -> FastAPI:
    main = importlib.import_module("main")
    assert isinstance(main.app, FastAPI), "main.app must be a FastAPI instance"
    return main.app


def test_openapi_schema_builds(app: FastAPI):
    """Building the schema validates every route signature and Pydantic model."""
    schema = app.openapi()
    assert schema["paths"], f"{SERVICE} exposes no HTTP routes"


def test_health_route_registered(app: FastAPI):
    routes = {
        (r.path, method)
        for r in app.routes
        if isinstance(r, APIRoute)
        for method in r.methods
    }
    assert ("/api/v1/health", "GET") in routes, (
        "Docker healthcheck and CI rely on GET /api/v1/health"
    )


def test_no_duplicate_routes(app: FastAPI):
    """FastAPI silently lets the first of two identical routes win; the second is dead code."""
    seen = Counter(
        (r.path, method)
        for r in app.routes
        if isinstance(r, APIRoute)
        for method in r.methods
    )
    duplicates = sorted(f"{m} {p}" for (p, m), n in seen.items() if n > 1)
    assert not duplicates, f"Duplicate routes in {SERVICE}: {duplicates}"


def test_api_pages_follow_api_docs_enabled():
    """/docs, /redoc and /openapi.json are off unless API_DOCS_ENABLED is true
    (development), while app.openapi() still builds the schema (API reference
    GR-3). Runs in a fresh interpreter, because the setting is read when main
    is imported."""
    import subprocess
    import sys

    probe = (
        "import main;"
        "a = main.app;"
        "print(a.docs_url, a.redoc_url, a.openapi_url, bool(a.openapi()['paths']))"
    )
    off, on = "None None None True", "/docs /redoc /openapi.json True"
    for value, want in ((None, off), ("false", off), ("true", on)):
        env = {k: v for k, v in os.environ.items() if k.upper() != "API_DOCS_ENABLED"}
        if value is not None:
            env["API_DOCS_ENABLED"] = value
        out = subprocess.run(
            [sys.executable, "-c", probe],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert out.stdout.strip().splitlines()[-1] == want, (
            value,
            out.stdout,
            out.stderr[-500:],
        )


@pytest.mark.parametrize("name", ["kafka.producer", "kafka.consumer"])
def test_kafka_clients_sign_in_with_the_services_settings(name: str):
    if not Path(*name.split(".")).with_suffix(".py").is_file():
        pytest.skip(f"no {name} here")
    settings = importlib.import_module("config").settings
    options = importlib.import_module(name).events._connection
    assert (options["sasl_plain_username"], options["sasl_plain_password"]) == (
        settings.kafka_username,
        settings.kafka_password,
    )
