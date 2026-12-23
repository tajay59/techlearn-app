"""The log format (techlearn_common.logs, CON-4): every line is one JSON object,
whoever wrote it, without secrets or personal data.

With TL_IMPL=service, run from a service's folder, the lines go through the
logging that the service's `main.py` sets up, and through the uvicorn (and, in
asset-svc, the Celery) that it runs with.
"""

import asyncio
import importlib.util
import io
import json
import logging
import logging.config
import os
from pathlib import Path

import pytest
import structlog

from techlearn_common import logs

SERVICE = os.environ.get("TL_IMPL") == "service"


class Lines:
    """What was written, parsed: a line that isn't JSON fails the test."""

    def __init__(self):
        self.stream = io.StringIO()
        self.attach()

    def attach(self):
        (handler,) = logging.getLogger().handlers
        assert isinstance(handler, logging.StreamHandler)
        handler.setStream(self.stream)

    def all(self) -> list[dict]:
        return [json.loads(line) for line in self.stream.getvalue().splitlines()]

    def one(self) -> dict:
        (line,) = self.all()
        return line


@pytest.fixture
def lines(monkeypatch):
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", [])
    if SERVICE:
        # What main.py does, again: another test may have imported it already.
        main = importlib.import_module("main")
        assert main.configure_logging is logs.configure_logging
    logs.configure_logging()
    yield Lines()
    structlog.reset_defaults()


def test_a_structlog_line_is_json_with_its_fields(lines):
    structlog.get_logger("kafka.producer").warning(
        "kafka_send_failed", topic="tutorial.saved", attempts=2
    )
    line = lines.one()
    assert line.pop("timestamp").endswith("Z")
    assert line == {
        "level": "warning",
        "logger": "kafka.producer",
        "event": "kafka_send_failed",
        "topic": "tutorial.saved",
        "attempts": 2,
    }


def test_a_line_starts_with_the_time_the_level_and_the_event(lines):
    structlog.get_logger("a").info("thing_done", colour="red")
    assert list(lines.one()) == ["timestamp", "level", "logger", "event", "colour"]


def test_a_library_line_has_the_same_format(lines):
    logging.getLogger("aiokafka.cluster").error("Topic %s not found", "email.otp")
    line = lines.one()
    assert line["event"] == "Topic email.otp not found"
    assert (line["level"], line["logger"]) == ("error", "aiokafka.cluster")
    assert set(line) == {"timestamp", "level", "logger", "event"}


def test_info_is_the_lowest_level_written(lines):
    structlog.get_logger("a").debug("detail")
    logging.getLogger("a").debug("detail")
    assert lines.all() == []


@pytest.mark.parametrize("library", [False, True])
def test_an_exception_is_one_line_with_its_traceback(lines, library):
    try:
        raise ValueError("first\nsecond")
    except ValueError:
        log = logging.getLogger("a") if library else structlog.get_logger("a")
        log.exception("thing_failed")
    line = lines.one()
    assert (line["event"], line["level"]) == ("thing_failed", "error")
    assert line["exception"].startswith("Traceback")
    assert line["exception"].endswith("ValueError: first\nsecond")


def test_positional_arguments_still_work(lines):
    structlog.get_logger("a").warning("failed for %s: %s", "x1", ValueError("no"))
    assert lines.one()["event"] == "failed for x1: no"


def test_values_json_does_not_know_are_written_as_text(lines):
    structlog.get_logger("a").info("thing", path=Path("a"), ids={"b"}, none=None)
    line = lines.one()
    assert line["path"] == repr(Path("a"))
    assert line["ids"] == ["b"] and line["none"] is None


# nothing secret, nothing personal


def test_secret_fields_are_never_written(lines):
    structlog.get_logger("a").info(
        "thing",
        password="hunter2",
        payload={"otp": "123456", "Authorization": "Bearer abc", "id": "7"},
        items=[{"token": "abc"}],
    )
    line = lines.one()
    assert line["password"] == "[redacted]"
    assert line["payload"] == {
        "otp": "[redacted]",
        "Authorization": "[redacted]",
        "id": "7",
    }
    assert line["items"] == [{"token": "[redacted]"}]


@pytest.mark.parametrize(
    ("text", "written"),
    [
        ("no user ann.b+c@mail.example.org here", "no user [e-mail] here"),
        (
            "mongodb://svc:p%40ss@mongodb:27017/x failed",
            "mongodb://[redacted]@mongodb:27017/x failed",
        ),
        (  # an "@" in the password that should have been %40
            "mqtt://dev:p@ss:w@broker.example.com:1883 refused",
            "mqtt://[redacted]@broker.example.com:1883 refused",
        ),
        (
            "GET /ws?topic=a&ticket=abc123 failed",
            "GET /ws?topic=a&ticket=[redacted] failed",
        ),
        ("celery@worker ready, 3 @ 5", "celery@worker ready, 3 @ 5"),
    ],
)
def test_text_is_cleaned_in_messages_fields_and_tracebacks(lines, text, written):
    logging.getLogger("a").warning("%s", text)
    structlog.get_logger("a").warning("thing", error=ValueError(text))
    try:
        raise ValueError(text)
    except ValueError:
        structlog.get_logger("a").exception("thing")
    message, field, traceback = lines.all()
    assert message["event"] == written
    assert field["error"] == repr(ValueError(written))
    assert traceback["exception"].endswith(f"ValueError: {written}")


def test_a_very_long_text_is_cleaned_quickly(lines):
    import time

    start = time.perf_counter()
    structlog.get_logger("a").info("thing", text="a" * 300_000 + "@")
    assert time.perf_counter() - start < 5
    assert len(lines.one()["text"]) == 300_001


# uvicorn


def test_a_request_line_has_fields_and_no_query_or_client(lines):
    """The call that uvicorn's protocols make."""
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d',
        "10.0.0.7:5",
        "GET",
        "/api/v1/search?q=me",
        "1.1",
        200,
    )
    line = lines.one()
    del line["timestamp"]
    assert line == {
        "level": "info",
        "logger": "uvicorn.access",
        "event": "http_request",
        "method": "GET",
        "status": 200,
        "path": "/api/v1/search",
    }


@pytest.mark.parametrize(
    ("message", "args", "status"),
    [
        ('%s - "WebSocket %s" [accepted]', (), "accepted"),
        ('%s - "WebSocket %s" 403', (), 403),
        ('%s - "WebSocket %s" %d', (418,), 418),
    ],
)
def test_a_websocket_line_has_fields_and_no_ticket(lines, message, args, status):
    logging.getLogger("uvicorn.error").info(
        message, "10.0.0.7:5", "/ws/notifications?ticket=abc", *args
    )
    line = lines.one()
    assert (line["event"], line["path"]) == ("websocket", "/ws/notifications")
    assert line["status"] == status
    assert "10.0.0.7" not in lines.stream.getvalue()


def test_another_uvicorn_line_keeps_its_text(lines):
    logging.getLogger("uvicorn.error").info("Started server process [%d]", 7)
    assert lines.one()["event"] == "Started server process [7]"


async def _app(scope, receive, send):
    if scope["type"] == "websocket":
        await send({"type": "websocket.close"})
        return
    if scope["path"] == "/fails":
        raise RuntimeError("no such luck")
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b""})


@pytest.mark.skipif(not SERVICE, reason="the package itself doesn't install uvicorn")
def test_the_services_uvicorn_writes_this_format(lines):
    """A real server, set up from log_config.json as the images do. It fails if
    a new uvicorn words its lines differently, so that a query string would be
    logged again."""
    uvicorn = pytest.importorskip("uvicorn")
    has_sockets = importlib.util.find_spec("wsproto") is not None  # tutorial-svc
    config = uvicorn.Config(
        _app,
        port=0,
        lifespan="off",
        ws="wsproto" if has_sockets else "none",
        log_config=str(logs.CONFIG_FILE),
    )
    lines.attach()  # Config has set the logging up again

    async def ask(port, path, *headers):
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(
            "\r\n".join(
                [f"GET {path} HTTP/1.1", "Host: test", *headers, "", ""]
            ).encode()
        )
        await writer.drain()
        await asyncio.wait_for(reader.readline(), 10)
        writer.close()

    async def go():
        server = uvicorn.Server(config)
        task = asyncio.create_task(server.serve())
        while not server.started:  # noqa: ASYNC110 - uvicorn offers no event
            await asyncio.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        await ask(port, "/fine?q=secret-word", "Connection: close")
        await ask(port, "/fails?q=secret-word", "Connection: close")
        if has_sockets:
            await ask(
                port,
                "/ws?ticket=secret-word",
                "Upgrade: websocket",
                "Connection: Upgrade",
                f"Sec-WebSocket-Key: {'A' * 22}==",
                "Sec-WebSocket-Version: 13",
            )
        server.should_exit = True
        await task

    asyncio.run(go())
    assert "secret-word" not in lines.stream.getvalue()
    written = lines.all()
    requests = {
        line["path"]: line["status"]
        for line in written
        if line["event"] == "http_request"
    }
    assert requests == {"/fine": 200, "/fails": 500}
    assert any("no such luck" in line.get("exception", "") for line in written)
    sockets = [line for line in written if line["event"] == "websocket"]
    assert [(s["path"], s["status"]) for s in sockets] == [("/ws", 403)] * has_sockets


@pytest.mark.skipif(not SERVICE, reason="run from a service's folder")
def test_celery_leaves_the_format_alone(lines):
    if not Path("celery_app.py").is_file():
        pytest.skip("this service has no Celery")
    log = importlib.import_module("celery.app.log")
    celery_app = importlib.import_module("celery_app").celery_app
    log.Logging._setup = False  # as in a worker that starts
    assert celery_app.log.setup(loglevel="INFO", redirect_stdouts=True)
    lines.attach()
    logging.getLogger("celery.worker.strategy").info("Task %s received", "x")
    assert lines.one()["event"] == "Task x received"
