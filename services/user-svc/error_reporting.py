"""Error reports to Sentry, with personal data removed first (TRD OPS-2, PRD PLT-4).

Off unless SENTRY_DSN is set. Only errors are sent: unhandled exceptions in
requests, and error lines logged through the standard logging module (the
libraries, the Kafka consumers); no performance traces. Before an
event leaves the service it loses the user, cookies, headers other than a few
harmless ones, query strings, request bodies and local variables; keys that look
like secrets or personal data are blanked, and e-mail addresses are masked
wherever they appear, as are "token=…"-style secrets and bearer tokens in text.

Every service has the same copy of this file until the shared package (roadmap
P1-4); tests/service_smoke/test_error_reporting.py checks each copy.
"""

import os
import re
from typing import Any
from urllib.parse import urlsplit, urlunsplit

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
SENSITIVE_KEY = re.compile(
    r"pass|secret|token|ticket|api_?key|private_?key|(?<!status_)code|otp|authori[sz]ation|cookie|session"
    r"|e-?mail|phone|username|(?:full|first|last|display)_?name|^name$|address|^ip$|ip_?addr|remote_addr",
    re.IGNORECASE,
)
# "token=…", "password: …" and "Bearer …" inside a message or a log line
SECRET_IN_TEXT = re.compile(
    r"\b(pass(?:word)?|secret|token|api_?key|otp|code|session(?:_id)?)([\"']?\s*[:=]\s*[\"']?)[^\s\"'&,;}]+",
    re.IGNORECASE,
)
BEARER = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]+=*")
SAFE_HEADERS = {
    "user-agent",
    "content-type",
    "content-length",
    "accept",
    "host",
    "x-request-id",
}
REMOVED = "[removed]"


def _strip_query(url: Any) -> Any:
    if not isinstance(url, str) or "?" not in url:
        return url
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def _scrub(value: Any, keys: bool) -> Any:
    """Masks e-mail addresses in every string; with keys=True also blanks the
    values of keys that look sensitive."""
    if isinstance(value, str):
        value = EMAIL.sub("[email]", value)
        value = SECRET_IN_TEXT.sub(
            lambda m: f"{m.group(1)}{m.group(2)}{REMOVED}", value
        )
        return BEARER.sub(f"Bearer {REMOVED}", value)
    if isinstance(value, dict):
        return {
            k: REMOVED
            if keys and isinstance(k, str) and SENSITIVE_KEY.search(k)
            else _scrub(v, keys)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_scrub(v, keys) for v in value]
    return value


def scrub_event(event: dict, hint: Any = None) -> dict:
    event.pop("user", None)
    request = event.get("request")
    if isinstance(request, dict):
        for field in ("cookies", "data", "env", "query_string"):
            request.pop(field, None)
        request["url"] = _strip_query(request.get("url"))
        headers = request.get("headers") or {}
        request["headers"] = {
            k: v for k, v in headers.items() if k.lower() in SAFE_HEADERS
        }
    for field in ("extra", "contexts", "tags"):
        if field in event:
            # Sentry's own contexts (runtime, os, trace) carry no personal data,
            # but their key names can look sensitive ("name"), so only mask there.
            event[field] = _scrub(event[field], keys=field != "contexts")
    crumbs = event.get("breadcrumbs")
    values = crumbs.get("values") if isinstance(crumbs, dict) else crumbs
    for crumb in values or []:
        scrub_breadcrumb(crumb)
    return _scrub(event, keys=False)


def scrub_breadcrumb(crumb: dict, hint: Any = None) -> dict:
    data = crumb.get("data")
    if isinstance(data, dict):
        data = _scrub(data, keys=True)
        for field in ("url", "from", "to"):
            if field in data:
                data[field] = _strip_query(data[field])
        crumb["data"] = data
    if "message" in crumb:
        crumb["message"] = _scrub(crumb["message"], keys=False)
    return crumb


def init_error_reporting(service: str) -> bool:
    """Starts Sentry when SENTRY_DSN is set; returns whether it did."""
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn:
        return False
    import sentry_sdk

    sentry_sdk.init(
        dsn=dsn,
        environment=os.environ.get("SENTRY_ENVIRONMENT", "").strip() or "production",
        release=os.environ.get("SENTRY_RELEASE", "").strip() or None,
        server_name=service,
        # What the integrations collect (sentry-sdk 3): no user, cookies, query
        # parameters, bodies, local variables, database query values or queue
        # payloads, and only the harmless headers. scrub_event checks again.
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_headers": {
                "request": {"mode": "allowlist", "terms": sorted(SAFE_HEADERS)}
            },
            "http_bodies": [],
            "url_query_params": {"mode": "off"},
            "stack_frame_variables": False,
            "database_query_data": False,
            "queues": False,
        },
        max_request_body_size="never",
        traces_sample_rate=0.0,
        before_send=scrub_event,
        before_breadcrumb=scrub_breadcrumb,
    )
    sentry_sdk.set_tag("service", service)
    return True
