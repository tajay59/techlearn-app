"""Errors as RFC 9457 problems (techlearn_common.problems, decision A-2)."""

import pytest
from fastapi import FastAPI, HTTPException, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator
from pydantic_core import PydanticCustomError

from techlearn_common.problems import (
    KINDS,
    MAX_ERRORS,
    TYPE_BASE,
    Problem,
    add_problem_details,
)


class Dot(BaseModel):
    kind: str = "dot"
    size: int


class Person(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=12)
    dots: list[Dot | str] = []

    @field_validator("email")
    @classmethod
    def has_at(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("Enter a valid e-mail address")
        return v


class Invite(BaseModel):
    to: str

    @field_validator("to")
    @classmethod
    def as_email_str_does(cls, v: str) -> str:
        """pydantic's EmailStr, whose library this package doesn't have."""
        raise PydanticCustomError(
            "value_error",
            "value is not a valid email address: {reason}",
            {"reason": "An email address must have an @-sign."},
        )


GOOD = {"email": "ada@example.com", "password": "correct horse"}


@pytest.fixture
def client():
    app = FastAPI()
    add_problem_details(app)

    @app.get("/plain/{status}")
    async def plain(status: int, detail: str | None = None, wait: str | None = None):
        raise HTTPException(status, detail, {"Retry-After": wait} if wait else None)

    @app.get("/locked")
    async def locked():
        raise Problem("tutorial-locked", "Ada is editing this.", locked_by="Ada")

    @app.get("/bug")
    async def bug():
        raise RuntimeError("the secret reason")

    @app.post("/invite")
    async def invite(body: Invite):
        return body

    @app.post("/people")
    async def people(body: Person, page: int = Query(1, ge=1)):
        return body

    return TestClient(app, raise_server_exceptions=False)


def test_a_named_problem_has_every_member_and_its_own_extras(client):
    r = client.get("/locked", headers={"X-Kong-Request-Id": "8f6c"})
    assert (r.status_code, r.headers["content-type"]) == (
        423,
        "application/problem+json",
    )
    assert r.json() == {
        "type": TYPE_BASE + "tutorial-locked",
        "title": "Tutorial is being edited",
        "status": 423,
        "detail": "Ada is editing this.",
        "instance": "/locked",
        "request_id": "8f6c",
        "locked_by": "Ada",
    }


@pytest.mark.parametrize(
    ("status", "kind"),
    [
        (400, "bad-request"),
        (401, "unauthenticated"),
        (403, "forbidden"),
        (404, "not-found"),
        (409, "conflict"),
        (422, "validation-failed"),
        (503, "service-unavailable"),
    ],
)
def test_a_plain_refusal_gets_the_kind_of_its_status(client, status, kind):
    said = client.get(f"/plain/{status}", params={"detail": "Because."}).json()
    assert (said["type"], said["detail"]) == (TYPE_BASE + kind, "Because.")
    bare = client.get(f"/plain/{status}").json()
    assert bare["detail"] == KINDS[kind].detail
    assert "request_id" not in bare


def test_a_status_without_a_kind_says_no_more_than_the_status(client):
    r = client.post("/locked")
    assert r.status_code == 405 and r.headers["allow"] == "GET"
    assert (r.json()["type"], r.json()["title"]) == (
        "about:blank",
        "Method Not Allowed",
    )


def test_how_long_to_wait_is_in_the_body_too(client):
    r = client.get("/plain/429", params={"wait": "60"})
    assert (r.headers["retry-after"], r.json()["retry_after"]) == ("60", 60)


def test_an_unknown_address_is_a_problem_too(client):
    r = client.get("/nothing")
    assert r.json()["type"] == TYPE_BASE + "not-found"


def test_a_bug_never_says_why(client):
    r = client.get("/bug")
    assert r.status_code == 500 and "secret" not in r.text
    assert r.json()["type"] == TYPE_BASE + "internal-error"
    assert r.headers["x-content-type-options"] == "nosniff"


def refused(client, body, **options) -> dict:
    r = client.post("/people", json=body, **options)
    assert r.status_code == 422, r.text
    assert r.json()["type"] == TYPE_BASE + "validation-failed"
    return r.json()


def test_every_wrong_field_is_listed_and_nothing_sent_is_repeated(client):
    problem = refused(client, {"email": "ada", "password": "hunter2"})
    assert problem["detail"] == "2 fields are not valid: email, password."
    assert problem["errors"] == [
        {"pointer": "#/email", "detail": "Enter a valid e-mail address"},
        {
            "pointer": "#/password",
            "detail": "String should have at least 12 characters",
        },
    ]
    assert "hunter2" not in str(problem)


def test_one_wrong_field_is_said_in_the_sentence(client):
    assert refused(client, GOOD | {"email": "ada"})["detail"] == (
        "Enter a valid e-mail address"
    )
    missing = refused(client, {"email": "ada@example.com"})
    assert missing["detail"] == "password: Field required."
    assert missing["errors"][0]["pointer"] == "#/password"


def test_a_wrong_address_is_said_in_one_sentence(client):
    problem = client.post("/invite", json={"to": "nobody"}).json()
    says = "An email address must have an @-sign."
    assert problem["detail"] == says
    assert problem["errors"] == [{"pointer": "#/to", "detail": says}]


def test_a_parameter_is_named_as_one(client):
    problem = refused(client, GOOD, params={"page": 0})
    assert problem["errors"][0]["parameter"] == "page"


def test_a_pointer_leads_to_a_place_in_the_body(client):
    """Not through the members of a union that pydantic tried."""
    problem = refused(client, GOOD | {"dots": ["a", {"size": "big"}]})
    pointers = {e["pointer"] for e in problem["errors"]}
    assert pointers == {"#/dots/1/size", "#/dots/1"}


def test_a_body_that_isnt_json_is_said_so(client):
    r = client.post(
        "/people", content="{", headers={"Content-Type": "application/json"}
    )
    assert r.json()["detail"] == "The body isn't valid JSON."


def test_thousands_of_errors_make_a_short_answer(client):
    problem = refused(client, GOOD | {"dots": [{"size": "big"}] * 1000})
    assert len(problem["errors"]) == MAX_ERRORS


def test_an_extension_cannot_replace_a_member():
    with pytest.raises(ValueError, match="not an extension: status"):
        Problem("conflict", status=200)
