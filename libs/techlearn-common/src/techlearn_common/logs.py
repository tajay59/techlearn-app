# pyright: strict
"""One log format for every service: a JSON object per line on stdout
(CONTRIBUTING 5.9 and CON-4, ADR-0028).

    {"timestamp": "...", "level": "warning", "logger": "kafka.producer",
     "event": "kafka_send_failed", "topic": "tutorial.saved", "error": "..."}

`configure_logging()` runs in each service's `main.py`, and in asset-svc's
`celery_app.py`. structlog hands its lines to the standard library's logging,
where one handler writes them, so the lines of uvicorn, aiokafka and Celery
come out in the same format. That handler is described in `log_config.json`,
because the images also give the file to uvicorn (UVICORN_LOG_CONFIG): with
several workers uvicorn's parent process never imports the service.

A line holds no secrets and no personal data, whoever wrote it: see `_clean`.
"""

import json
import logging.config
import re
from pathlib import Path
from typing import Any, TypeIs

import structlog
from structlog.typing import EventDict

from techlearn_common.narrow import is_dict

CONFIG_FILE = Path(__file__).with_name("log_config.json")

# Fields whose value is never logged, whatever it is.
SECRET_FIELDS = {
    "access_token",
    "authorization",
    "cookie",
    "invite_token",
    "otp",
    "password",
    "refresh_token",
    "secret",
    "ticket",
    "token",
}
REDACTED = "[redacted]"

# In any text, such as the message of an exception: what stands between the
# scheme and the host of an address (mongodb://user:password@host), the value
# of a secret query parameter, and e-mail addresses. The first part of an
# address has at most 64 characters, which also keeps the search quick.
_IN_TEXT = (
    (re.compile(r"(?<=://)[^\s/]{1,512}@"), f"{REDACTED}@"),
    (
        re.compile(rf"([?&](?:{'|'.join(sorted(SECRET_FIELDS))})=)[^&\s\"']+"),
        rf"\1{REDACTED}",
    ),
    (re.compile(r"[\w.%+-]{1,64}@[\w-]+(?:\.[\w-]+)+"), "[e-mail]"),
)


def _is_collection(
    value: object,
) -> TypeIs[list[Any] | tuple[Any, ...] | set[Any] | frozenset[Any]]:
    return isinstance(value, (list, tuple, set, frozenset))


def _is_tuple(value: object) -> TypeIs[tuple[Any, ...]]:
    return isinstance(value, tuple)


def _clean(value: Any, name: str | None = None) -> Any:
    """A copy of a field's value without secrets and personal data. The rules
    for what to log (CONTRIBUTING 5.9) come first; this catches what slips
    past them, and what libraries write."""
    if name in SECRET_FIELDS and value:
        return REDACTED
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if is_dict(value):
        return {str(k): _clean(v, str(k).lower()) for k, v in value.items()}
    if _is_collection(value):
        return [_clean(v) for v in value]
    text = value if isinstance(value, str) else repr(value)
    for pattern, instead in _IN_TEXT:
        text = pattern.sub(instead, text)
    return text


def _uvicorn_request(_logger: Any, _method: str, event: EventDict) -> EventDict:
    """Give uvicorn's line about a request or a WebSocket fields of its own.
    The query string stays out (it can hold a socket's ticket, or what someone
    searched for), and so does the client, which is nginx or Kong."""
    record: logging.LogRecord = event["_record"]
    args = event.pop("positional_args", None)
    if not record.name.startswith("uvicorn.") or not _is_tuple(args):
        return event
    if record.name == "uvicorn.access" and len(args) == 5:
        _client, method, path, _version, status = args
        event.update(event="http_request", method=method, status=status)
    elif '"WebSocket %s"' in str(record.msg) and len(args) >= 2:
        path = args[1]
        status = event["event"].rpartition('" ')[2].strip("[]")
        status = int(status) if status.isdigit() else status  # 403, or "accepted"
        event.update(event="websocket", status=status)
    else:
        return event
    event["path"] = str(path).partition("?")[0]
    return event


def _finish(_logger: Any, _method: str, event: EventDict) -> EventDict:
    """The fields every line has come first, then the others, cleaned."""
    event = _clean(dict(event))
    names = ("timestamp", "level", "logger", "event")
    first = {k: event.pop(k) for k in names if k in event}
    first.update(event)
    return first


def json_formatter() -> structlog.stdlib.ProcessorFormatter:
    """The formatter named in log_config.json, for structlog's lines and the
    standard library's alike."""
    return structlog.stdlib.ProcessorFormatter(
        processors=[
            _uvicorn_request,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            _finish,
            structlog.processors.JSONRenderer(),
        ],
        pass_foreign_args=True,
    )


def configure_logging() -> None:
    """Call once at start-up, before anything is logged."""
    logging.config.dictConfig(json.loads(CONFIG_FILE.read_text("utf-8")))
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
    )
