# pyright: strict
"""Every error answer is an RFC 9457 problem (docs/api/README.md, section 5.2;
decision A-2).

A service's `main.py` calls `add_problem_details(app)` once. Then

- `raise Problem("tutorial-locked", "Grace is editing this.", locked_by="Grace")`
  answers with that kind of problem and its extra members;
- a plain `HTTPException` answers with the kind that fits its status, and its
  `detail`, which must be a sentence for the reader;
- a request that doesn't match the schema answers `validation-failed` with every
  field that is wrong, and never repeats what was sent: it can hold a password;
- a bug answers `internal-error`, without saying why.

`add_problem_details` has a type for the codes in the table below only. Clients
act on `type`, so a new kind of refusal gets a name here and a row in the README.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request

from techlearn_common.narrow import is_dict, is_list
from techlearn_common.web import SECURITY_HEADERS

TYPE_BASE = "https://tutorials.yanacreations.com/problems/"
MEDIA_TYPE = "application/problem+json"
REQUEST_ID_HEADER = "X-Kong-Request-Id"  # Kong adds it to what it passes on
MAX_ERRORS = 100  # a page tree can be wrong in thousands of places


@dataclass(frozen=True)
class Kind:
    status: int
    title: str
    detail: str  # when the code gives none


KINDS: dict[str, Kind] = {
    "bad-request": Kind(
        400, "The request can't be carried out", "The request can't be carried out."
    ),
    "unauthenticated": Kind(401, "Sign in first", "Sign in to do this."),
    "forbidden": Kind(403, "Not allowed", "Your account may not do this."),
    "not-found": Kind(404, "Not found", "There is nothing here, or not for you."),
    "conflict": Kind(
        409,
        "The request doesn't fit the current state",
        "This can't be done as things are now.",
    ),
    "invalid-transition": Kind(
        409,
        "Not possible in this state",
        "This action isn't possible in the current state.",
    ),
    "edited-meanwhile": Kind(
        409,
        "Changed by someone else meanwhile",
        "Someone changed this meanwhile. Reload it and try again.",
    ),
    "file-in-use": Kind(409, "The file is in use", "This file is in use."),
    "already-exists": Kind(409, "Already taken", "This already exists."),
    "payload-too-large": Kind(413, "The upload is too large", "The upload is too big."),
    "unsupported-media-type": Kind(
        415, "The file type isn't accepted", "This type of file isn't accepted."
    ),
    "validation-failed": Kind(
        422, "The request is not valid", "The request is not valid."
    ),
    "tutorial-locked": Kind(
        423, "Tutorial is being edited", "Someone else is editing this tutorial."
    ),
    "lock-needed": Kind(
        423, "The editing lock is needed", "Open the tutorial for editing first."
    ),
    "rate-limited": Kind(
        429, "Too many requests", "Too many requests. Wait a moment, then try again."
    ),
    "account-locked": Kind(
        429,
        "Too many failed sign-ins",
        "Too many failed sign-ins. Wait a while, then try again.",
    ),
    "internal-error": Kind(
        500, "Something went wrong", "Something went wrong on our side. Try again."
    ),
    "service-unavailable": Kind(
        503, "Not available right now", "The site is busy. Try again in a moment."
    ),
    "insufficient-storage": Kind(507, "Storage is full", "Storage is full."),
}

# What a plain HTTPException is, by its status.
_BY_STATUS = {
    400: "bad-request",
    401: "unauthenticated",
    403: "forbidden",
    404: "not-found",
    409: "conflict",
    413: "payload-too-large",
    415: "unsupported-media-type",
    422: "validation-failed",
    423: "tutorial-locked",
    429: "rate-limited",
    500: "internal-error",
    503: "service-unavailable",
    507: "insufficient-storage",
}

_MEMBERS = {"type", "title", "status", "detail", "instance", "request_id"}


class Problem(HTTPException):
    """A refusal of a named kind, with the extra members a client can act on."""

    def __init__(
        self,
        kind: str,
        detail: str | None = None,
        *,
        headers: Mapping[str, str] | None = None,
        **extensions: Any,
    ):
        super().__init__(
            KINDS[kind].status, detail or KINDS[kind].detail, dict(headers or {})
        )
        if clash := _MEMBERS & extensions.keys():
            raise ValueError(f"not an extension: {', '.join(sorted(clash))}")
        self.kind = kind
        self.extensions = extensions


def _response(
    request: Request,
    kind: str | None,
    status: int,
    detail: str | None,
    extensions: Mapping[str, Any],
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    if kind:
        type_, title = TYPE_BASE + kind, KINDS[kind].title
        detail = detail or KINDS[kind].detail
    else:  # RFC 9457: no more to say than the status does
        type_, title = "about:blank", HTTPStatus(status).phrase
        detail = detail or f"{title}."
    body: dict[str, Any] = {
        "type": type_,
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
    }
    if request_id := request.headers.get(REQUEST_ID_HEADER):
        body["request_id"] = request_id
    return JSONResponse(
        {**body, **extensions}, status, dict(headers or {}), media_type=MEDIA_TYPE
    )


def _retry_after(headers: Mapping[str, str]) -> dict[str, int]:
    value = next((v for k, v in headers.items() if k.lower() == "retry-after"), "")
    return {"retry_after": int(value)} if value.isdecimal() else {}


async def http_problem(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    headers = exc.headers or {}
    extensions: dict[str, Any] = _retry_after(headers)
    if isinstance(exc, Problem):
        kind: str | None = exc.kind
        extensions |= exc.extensions
    else:
        kind = _BY_STATUS.get(exc.status_code)
        if kind == "validation-failed":
            extensions["errors"] = []
    # Starlette fills in the status's own name when the code gives no detail.
    named = exc.detail == HTTPStatus(exc.status_code).phrase
    detail = None if named else str(exc.detail)
    return _response(request, kind, exc.status_code, detail, extensions, headers)


def _path_in(body: object, loc: Sequence[int | str], missing: bool) -> list[str]:
    """Where in the body the error is. Pydantic's own path also names the member
    of a union it tried, which is nowhere in the body: those are left out."""
    path: list[str] = []
    here = body
    for i, step in enumerate(loc):
        if is_dict(here) and step in here:
            here = here[step]
        elif is_list(here) and isinstance(step, int) and step < len(here):
            here = here[step]
        elif not (missing and i == len(loc) - 1):
            continue
        path.append(str(step))
    return path


def _escape(step: str) -> str:
    return step.replace("~", "~0").replace("/", "~1")


def _text(error: Mapping[str, Any]) -> str:
    """What is wrong, without what pydantic puts before a validator's sentence."""
    text = str(error["msg"])
    for prefix in (
        "Value error, ",
        "Assertion failed, ",
        "value is not a valid email address: ",
    ):
        text = text.removeprefix(prefix)
    return text


def _field_error(error: Mapping[str, Any], body: object) -> tuple[str, dict[str, str]]:
    """The field's name, for the sentence, and its entry in `errors`."""
    where, *loc = error["loc"] or ("body",)
    text = _text(error)
    if error["type"] == "json_invalid":
        return "", {"pointer": "#", "detail": "The body isn't valid JSON."}
    if where == "body":
        path = _path_in(body, loc, error["type"] == "missing")
        name = next((s for s in reversed(path) if not s.isdecimal()), "")
        return name, {
            "pointer": "#" + "".join(f"/{_escape(s)}" for s in path),
            "detail": text,
        }
    name = str(loc[0]) if loc else str(where)
    return name, {"parameter": name, "detail": text}


def _sentence(errors: Sequence[Mapping[str, Any]], names: Sequence[str]) -> str:
    if len(errors) == 1:
        (error,) = errors
        text = _text(error)
        # Validators, ours and the e-mail one, write a sentence; pydantic's own
        # checks say what, not where.
        if error["type"] in ("value_error", "assertion_error"):
            return text
        if error["type"] == "json_invalid":
            return "The body isn't valid JSON."
        return f"{names[0]}: {text}." if names[0] else f"{text}."
    known = list(dict.fromkeys(n for n in names if n))
    if not known:
        return KINDS["validation-failed"].detail
    listed = ", ".join(known[:3])
    if len(known) > 3:
        listed += f" and {len(known) - 3} more"
    count = "1 field is" if len(known) == 1 else f"{len(known)} fields are"
    return f"{count} not valid: {listed}."


async def validation_problem(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    found = [_field_error(e, exc.body) for e in errors[:MAX_ERRORS]]
    return _response(
        request,
        "validation-failed",
        422,
        _sentence(errors, [name for name, _ in found]),
        {"errors": [entry for _, entry in found]},
    )


async def internal_problem(request: Request, _exc: Exception) -> JSONResponse:
    # Outside SecurityHeadersMiddleware. The exception itself goes on to the log.
    return _response(request, "internal-error", 500, None, {}, SECURITY_HEADERS)


def add_problem_details(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, http_problem)
    app.add_exception_handler(RequestValidationError, validation_problem)
    app.add_exception_handler(Exception, internal_problem)
