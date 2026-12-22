"""Each service's error_reporting.py (TRD OPS-2): off without SENTRY_DSN; with
it, an unhandled error reaches Sentry, and nothing personal goes with it.

A fake Sentry on 127.0.0.1 collects what the SDK sends. The request carries an
e-mail address, a password and a token in its query, an Authorization header,
a refresh-token cookie, a forwarded and a direct client address, and the
handler has a secret in a local variable and an e-mail address in its error.
"""

import asyncio
import gzip
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from fastapi import FastAPI

import error_reporting  # this service's copy: the test runs from its directory

LEAKS = (
    "reader@example.com",
    "reader%40example.com",
    "hunter2",
    "tok-abc",
    "ref-xyz",
    "203.0.113.9",
    "198.51.100.4",
    "local-secret-value",
)


def test_off_without_dsn(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert error_reporting.init_error_reporting("smoke") is False


class _FakeSentry(BaseHTTPRequestHandler):
    received: list[bytes] = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        encoding = self.headers.get("Content-Encoding", "")
        assert encoding in ("", "gzip"), f"unexpected encoding {encoding}"
        self.received.append(gzip.decompress(body) if encoding == "gzip" else body)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args):
        pass


def _without_source_lines(envelope: bytes) -> str:
    """The envelope's items, without the source lines Sentry shows around each
    frame: those are this file's code, which spells out the values it checks."""
    items = []
    for line in envelope.decode("utf-8", "replace").splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            items.append(line)
            continue
        for value in (item.get("exception") or {}).get("values") or []:
            for frame in (value.get("stacktrace") or {}).get("frames") or []:
                for key in ("pre_context", "context_line", "post_context"):
                    frame.pop(key, None)
        items.append(json.dumps(item))
    return "\n".join(items)


async def _get(app: FastAPI, path: str, query: str, headers: dict[str, str]) -> int:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "root_path": "",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": ("198.51.100.4", 50000),
        "server": ("testserver", 80),
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    try:
        await app(scope, receive, send)
    except RuntimeError:
        pass  # Starlette re-raises after answering 500
    return next(m["status"] for m in sent if m["type"] == "http.response.start")


def test_errors_reach_sentry_without_personal_data(monkeypatch):
    import sentry_sdk

    server = HTTPServer(("127.0.0.1", 0), _FakeSentry)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    _FakeSentry.received = []
    monkeypatch.setenv(
        "SENTRY_DSN", f"http://publickey@127.0.0.1:{server.server_address[1]}/1"
    )
    try:
        assert error_reporting.init_error_reporting("smoke") is True
        app = FastAPI()

        @app.get("/boom")
        async def boom():
            token = "local-secret-value"  # noqa: F841 - must not be sent
            raise RuntimeError(
                "could not notify reader@example.com with token=tok-abc (Bearer tok-abc)"
            )

        status = asyncio.run(
            _get(
                app,
                "/boom",
                "email=reader%40example.com&password=hunter2&token=tok-abc",
                {
                    "Authorization": "Bearer tok-abc",
                    "Cookie": "refresh_token=ref-xyz",
                    "X-Forwarded-For": "203.0.113.9",
                    "User-Agent": "smoke-test",
                },
            )
        )
        assert status == 500
        sentry_sdk.flush(timeout=5)
    finally:
        sentry_sdk.get_client().close(timeout=2)
        server.shutdown()

    sent = "\n".join(_without_source_lines(body) for body in _FakeSentry.received)
    assert "RuntimeError" in sent and "could not notify [email]" in sent, sent[:500]
    assert "smoke-test" in sent  # harmless headers stay
    found = [leak for leak in LEAKS if leak in sent]
    assert not found, f"sent to Sentry: {found}"
