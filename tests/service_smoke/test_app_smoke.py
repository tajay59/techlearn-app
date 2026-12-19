"""
Catches the failures that otherwise only show up when a container starts:
missing dependencies, import errors, broken Pydantic models, bad route
signatures, clashing routes and a missing health endpoint.
"""
import importlib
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
    assert ("/api/v1/health", "GET") in routes, "Docker healthcheck and CI rely on GET /api/v1/health"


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
