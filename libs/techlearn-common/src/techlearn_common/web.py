"""What every service's FastAPI app has in common (TAD RISK-19, ADR-0028): the
security headers on each answer, and `GET /api/v1/health`.

A service's `main.py` adds both:

    app.add_middleware(SecurityHeadersMiddleware)
    add_health(app, "user-svc", {"mongodb": lambda: mongodb.ping()})
"""

from collections.abc import Awaitable, Callable, Mapping

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

HEALTH_PATH = "/api/v1/health"

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}
HSTS = "max-age=31536000; includeSubDomains"

Check = Callable[[], Awaitable[object]]


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = HSTS
        return response


def add_health(app: FastAPI, service: str, checks: Mapping[str, Check]) -> None:
    """Add the health endpoint, which Docker's health check asks: 200 while
    every check passes, 503 with "degraded" when one raises. `checks` maps a
    name to a call that raises when that dependency doesn't answer; the answer
    says only "error", never why."""

    @app.get(HEALTH_PATH)
    async def health():
        results: dict[str, str] = {}
        for name, check in checks.items():
            try:
                await check()
                results[name] = "ok"
            except Exception:
                results[name] = "error"
        all_ok = all(v == "ok" for v in results.values())
        return JSONResponse(
            status_code=200 if all_ok else 503,
            content={
                "service": service,
                "status": "ok" if all_ok else "degraded",
                "checks": results,
            },
        )
