"""Changing a tutorial's details (PRD BLD-1, PUB-4; test finding TPF-1): who may,
when, and what is accepted."""

import asyncio
from datetime import UTC, datetime

import pytest
from bson import ObjectId
from fastapi import HTTPException
from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from models.details import TutorialCreate, TutorialUpdate
from models.tutorial import TutorialTheme
from routers import tutorials as routes
from techlearn_common.problems import Problem

NOW = datetime(2026, 12, 18, tzinfo=UTC)
AUTHOR, OTHER = str(ObjectId()), str(ObjectId())


class FakeTutorials:
    """Holds one tutorial, and the addresses other tutorials have."""

    def __init__(self, doc=None, taken=(), status_now=None, duplicate=False):
        self.doc, self.taken = doc, set(taken)
        self.status_now, self.duplicate = status_now, duplicate
        self.filter = self.set = None

    async def find_one(self, query, projection=None):
        if "slug" in query:
            return {"_id": ObjectId()} if query["slug"] in self.taken else None
        return dict(self.doc) if self.doc and query["_id"] == self.doc["_id"] else None

    async def find_one_and_update(self, query, update, return_document=None):
        self.filter, self.set = query, update["$set"]
        if self.duplicate:
            raise DuplicateKeyError("slug")
        if query["status"] != (self.status_now or self.doc["status"]):
            return None
        doc = {**self.doc, "metadata": dict(self.doc.get("metadata") or {})}
        for key, value in self.set.items():
            if key.startswith("metadata."):
                doc["metadata"][key.split(".", 1)[1]] = value
            else:
                doc[key] = value
        return doc

    async def insert_one(self, doc):
        self.doc = doc
        return type("R", (), {"inserted_id": ObjectId()})()


IOT_ID = ObjectId()


class FakeTracks:
    def find(self, *a):
        return self

    async def to_list(self, length=None):
        return [
            {"_id": IOT_ID, "name": "IoT"},
            {"_id": ObjectId(), "name": "C++"},
            {"_id": ObjectId(), "name": "Robotics "},
        ]


class FakeDb:
    def __init__(self, tutorials):
        self.tutorials, self.tracks = tutorials, FakeTracks()


class FakeCache:
    def __init__(self):
        self.deleted = []

    async def scan_iter(self, match=None, count=None):
        yield "tutorials:published:x"

    async def delete(self, *keys):
        self.deleted += keys


def tutorial(**over):
    return {
        "_id": ObjectId(),
        "slug": "old-address",
        "title": "Old",
        "subtitle": "",
        "description": "d",
        "category": "Electronics Basics",
        "tags": ["a"],
        "author_id": AUTHOR,
        "status": "draft",
        "created_at": NOW,
        "updated_at": NOW,
        "published_at": None,
        "published_version_id": None,
        "metadata": {"read_time_minutes": 7},
        "workflow": {},
        **over,
    }


def change(doc, body, role="author", user=AUTHOR, cache=None, **fake):
    tutorials = FakeTutorials(doc, **fake)
    result = asyncio.run(
        routes.update_tutorial(
            str(doc["_id"]),
            TutorialUpdate(**body),
            (user, role),
            FakeDb(tutorials),
            cache or FakeCache(),
        )
    )
    return result, tutorials


def refused(doc, body, **kwargs):
    with pytest.raises(HTTPException) as e:
        change(doc, body, **kwargs)
    return e.value


def extensions(error: HTTPException) -> dict:
    assert isinstance(error, Problem)
    return error.extensions


# --- who and when -------------------------------------------------------------


@pytest.mark.parametrize(
    "status", ["draft", "in_review", "approved", "published", "archived"]
)
@pytest.mark.parametrize(
    "role,user,allowed_after_draft",
    [
        ("author", AUTHOR, False),
        ("editor", OTHER, True),
        ("admin", OTHER, True),
        ("editor", AUTHOR, True),
    ],
)
def test_authors_change_drafts_editors_change_any(
    status, role, user, allowed_after_draft
):
    doc = tutorial(status=status)
    if status == "draft" or allowed_after_draft:
        result, _ = change(doc, {"title": "New"}, role=role, user=user)
        assert result["title"] == "New"
    else:
        assert refused(doc, {"title": "New"}, role=role, user=user).status_code == 403


@pytest.mark.parametrize(
    "role,user", [("author", OTHER), ("student", OTHER), ("student", AUTHOR)]
)
def test_others_cannot_change_even_a_draft(role, user):
    assert (
        refused(tutorial(), {"title": "New"}, role=role, user=user).status_code == 403
    )


def test_a_submit_at_the_same_moment_wins():
    assert (
        refused(tutorial(), {"title": "New"}, status_now="in_review").status_code == 409
    )


@pytest.mark.parametrize("status,cleared", [("published", True), ("draft", False)])
def test_the_cached_lists_are_cleared_for_a_published_tutorial(status, cleared):
    cache = FakeCache()
    change(tutorial(status=status), {"title": "New"}, role="editor", cache=cache)
    assert bool(cache.deleted) is cleared


def set_fonts(doc, role, user, **fake):
    tutorials = FakeTutorials(doc, **fake)
    return asyncio.run(
        routes.update_tutorial_theme(
            str(doc["_id"]),
            TutorialTheme(heading_font="Inter"),
            (user, role),
            FakeDb(tutorials),
        )
    )


@pytest.mark.parametrize(
    "status,role,user,allowed",
    [
        ("draft", "author", AUTHOR, True),
        ("in_review", "author", AUTHOR, False),
        ("approved", "author", AUTHOR, False),
        ("published", "author", AUTHOR, False),
        ("published", "editor", OTHER, True),
        ("in_review", "admin", OTHER, True),
        ("draft", "student", AUTHOR, False),
        ("draft", "author", OTHER, False),
    ],
)
def test_fonts_follow_the_same_rule(status, role, user, allowed):
    doc = tutorial(status=status)
    if allowed:
        assert set_fonts(doc, role, user)["theme"]["heading_font"] == "Inter"
    else:
        with pytest.raises(HTTPException) as e:
            set_fonts(doc, role, user)
        assert e.value.status_code == 403


def test_a_submit_at_the_same_moment_as_a_font_change_wins():
    with pytest.raises(HTTPException) as e:
        set_fonts(tutorial(), "author", AUTHOR, status_now="in_review")
    assert e.value.status_code == 409


# --- what changes ---------------------------------------------------------------


def test_only_the_fields_sent_change():
    _, tutorials = change(tutorial(), {"title": "  New  "})
    assert (
        set(tutorials.set) == {"title", "updated_at"}
        and tutorials.set["title"] == "New"
    )


def test_nothing_sent_writes_nothing():
    result, tutorials = change(tutorial(), {})
    assert tutorials.set is None and result["title"] == "Old"


def test_difficulty_keeps_the_other_metadata_and_null_clears_it():
    result, tutorials = change(tutorial(), {"metadata": {"difficulty": "advanced"}})
    assert result["metadata"] == {"read_time_minutes": 7, "difficulty": "advanced"}
    assert "metadata" not in tutorials.set
    result, _ = change(
        tutorial(metadata={"difficulty": "advanced"}),
        {"metadata": {"difficulty": None}},
    )
    assert result["metadata"]["difficulty"] is None


def test_difficulty_on_a_tutorial_without_metadata():
    _, tutorials = change(
        tutorial(metadata=None), {"metadata": {"difficulty": "beginner"}}
    )
    assert tutorials.set["metadata"] == {"difficulty": "beginner"}


def test_null_clears_description_track_and_tags():
    result, _ = change(
        tutorial(), {"description": None, "category": None, "tags": None}
    )
    assert (result["description"], result["category"], result["tags"]) == ("", "", [])


def test_a_track_is_stored_as_admins_wrote_it_with_its_id():
    result = change(tutorial(), {"category": "iot"})[0]
    assert result["category"] == "IoT" and result["track_id"] == str(IOT_ID)


def test_choosing_no_track_clears_the_id():
    assert (
        change(tutorial(track_id=IOT_ID, category="IoT"), {"category": None})[0][
            "track_id"
        ]
        is None
    )


def test_a_track_saved_with_a_space_can_be_chosen():
    # Stored as the track has it: the track counts compare the whole name.
    assert change(tutorial(), {"category": "Robotics "})[0]["category"] == "Robotics "


def test_an_unknown_track_is_refused_unless_the_tutorial_already_has_it():
    error = refused(tutorial(), {"category": "Nonsense"})
    assert (
        error.status_code == 422
        and extensions(error)["errors"][0]["pointer"] == "#/category"
    )
    kept = change(tutorial(), {"category": "Electronics Basics"})[0]
    assert kept["category"] == "Electronics Basics" and kept["track_id"] is None


# --- the address ------------------------------------------------------------------


def test_the_address_changes_before_the_first_publication():
    assert change(tutorial(), {"slug": "new-address"})[0]["slug"] == "new-address"


@pytest.mark.parametrize(
    "over",
    [
        {"status": "published"},
        {"published_at": NOW},
        {"published_version_id": ObjectId()},
    ],
)
def test_the_address_is_fixed_after_publication_even_for_an_admin(over):
    error = refused(tutorial(**over), {"slug": "new-address"}, role="admin")
    assert error.status_code == 409 and extensions(error) == {"field": "slug"}
    # Sending the same address back is not a change.
    assert (
        change(tutorial(**over), {"slug": "old-address", "title": "New"}, role="admin")[
            0
        ]["title"]
        == "New"
    )


@pytest.mark.parametrize("fake", [{"taken": ["new-address"]}, {"duplicate": True}])
def test_an_address_another_tutorial_has_is_refused(fake):
    error = refused(tutorial(), {"slug": "new-address"}, **fake)
    assert error.status_code == 409 and extensions(error) == {"field": "slug"}


@pytest.mark.parametrize(
    "slug",
    ["", "Has Spaces", "UPPER", "a--b", "-a", "a-", "a/b", "été", "a\n", "x" * 101],
)
def test_a_bad_address_is_refused(slug):
    error = refused(tutorial(), {"slug": slug})
    assert (
        error.status_code == 422
        and extensions(error)["errors"][0]["pointer"] == "#/slug"
    )


def test_an_older_address_can_be_sent_back_unchanged():
    long = "x" * 150
    assert (
        change(tutorial(slug=long), {"slug": long, "title": "New"})[0]["title"] == "New"
    )


# --- validation ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        {"title": "   "},
        {"title": None},
        {"title": "x" * 201},
        {"slug": None},
        {"description": "x" * 2001},
        {"metadata": {"difficulty": "expert"}},
        {"tags": ["a,b"]},
        {"tags": ["x" * 31]},
        {"tags": [str(i) for i in range(11)]},
        {"tags": "abc"},
    ],
)
def test_invalid_values_are_refused(body):
    with pytest.raises(ValidationError):
        TutorialUpdate(**body)


def test_tags_are_tidied():
    assert TutorialUpdate(tags=[" #MQTT ", "mqtt", "", "two   words"]).tags == [
        "MQTT",
        "two words",
    ]


# --- creating -------------------------------------------------------------------------


def create(monkeypatch, body):
    async def no_kafka(*a):
        pass

    monkeypatch.setattr(routes, "publish", no_kafka)
    return asyncio.run(
        routes.create_tutorial(
            TutorialCreate(**body), (AUTHOR, "author"), FakeDb(FakeTutorials())
        )
    )


def test_create_keeps_the_difficulty_and_checks_the_track(monkeypatch):
    doc = create(
        monkeypatch,
        {"title": "T", "category": "iot", "metadata": {"difficulty": "beginner"}},
    )
    assert (
        doc["category"] == "IoT"
        and doc["track_id"] == str(IOT_ID)
        and doc["metadata"] == {"difficulty": "beginner"}
    )
    with pytest.raises(HTTPException) as e:
        create(monkeypatch, {"title": "T", "category": "Nonsense"})
    assert e.value.status_code == 422


def test_an_address_made_from_a_long_title_is_within_the_limit(monkeypatch):
    slug = create(monkeypatch, {"title": "word " * 39})["slug"]
    assert len(slug) <= 94 and not slug.endswith("-")


def test_a_title_of_symbols_still_gets_an_address(monkeypatch):
    assert create(monkeypatch, {"title": "???"})["slug"] == "tutorial"
