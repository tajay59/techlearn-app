"""Series rules (PRD SER-1 to SER-10, Data Schema 5.20): who may do what,
which tutorials a save may name, and what readers see."""

import asyncio

import pytest
from bson import ObjectId
from fastapi import HTTPException
from pydantic import ValidationError

from models.series import SeriesCreate, SeriesSave
from routers import series as routes
from utils import series as rules

AUTHOR, OTHER, EDITOR = str(ObjectId()), str(ObjectId()), str(ObjectId())


def series(status="draft", author=AUTHOR, **over):
    return {
        "_id": ObjectId(),
        "slug": "avr-basics",
        "author_id": ObjectId(author),
        "status": status,
        "workflow": {},
        "published_version_id": None,
        **over,
    }


def tutorial(status="draft", author=AUTHOR, series_id=None, title="Part", minutes=None):
    return {
        "_id": ObjectId(),
        "title": title,
        "slug": title.lower().replace(" ", "-"),
        "status": status,
        "author_id": author,
        "series_id": series_id,
        "metadata": {"read_time_minutes": minutes} if minutes else {},
    }


def status_of(call) -> int:
    with pytest.raises(HTTPException) as e:
        call()
    return e.value.status_code


# ── Workflow (SER-8, SER-10) ─────────────────────────────────────────────────


@pytest.mark.parametrize("role", ["author", "editor", "student"])
def test_only_an_admin_submits_for_an_author_who_is_gone(role):
    rules.check_transition("submit", series(), OTHER, "admin", author_gone=True)
    for user, their_role, gone in ((OTHER, role, True), (OTHER, "admin", False)):
        with pytest.raises(HTTPException) as e:
            rules.check_transition("submit", series(), user, their_role, gone)
        assert e.value.status_code == 403


def test_tc_ser_10_only_the_series_author_submits_whatever_their_role():
    """TC-SER-10: the series' author submits; nobody else, even an editor."""
    rules.check_transition("submit", series(), AUTHOR, "author")
    rules.check_transition("submit", series(author=EDITOR), EDITOR, "editor")
    assert (
        status_of(lambda: rules.check_transition("submit", series(), OTHER, "author"))
        == 403
    )
    assert (
        status_of(lambda: rules.check_transition("submit", series(), EDITOR, "editor"))
        == 403
    )


def test_tc_ser_11_editors_and_admins_review_admins_publish():
    """TC-SER-11: the tutorial rules: editors and admins approve or send back,
    only admins publish, unpublish and archive."""
    s = series("in_review")
    for role in ("editor", "admin"):
        rules.check_transition("approve", s, EDITOR, role)
        rules.check_transition("request-changes", s, EDITOR, role)
        rules.check_transition("request-changes", series("approved"), EDITOR, role)
    assert (
        status_of(lambda: rules.check_transition("approve", s, AUTHOR, "author")) == 403
    )
    approved = series("approved")
    rules.check_transition("publish", approved, EDITOR, "admin")
    assert (
        status_of(lambda: rules.check_transition("publish", approved, EDITOR, "editor"))
        == 403
    )
    assert (
        status_of(
            lambda: rules.check_transition(
                "unpublish", series("published"), EDITOR, "editor"
            )
        )
        == 403
    )


def test_only_the_series_author_takes_it_back_and_only_before_approval():
    """TC-SER-21"""
    for role in ("author", "student"):  # their role may have changed since
        rules.check_transition("withdraw", series("in_review"), AUTHOR, role)
    for status, who, role, code in (
        ("in_review", OTHER, "author", 403),
        ("in_review", EDITOR, "admin", 403),
        ("approved", AUTHOR, "author", 409),
        ("draft", AUTHOR, "author", 409),
    ):
        s = series(status)
        assert (
            status_of(
                lambda s=s, w=who, r=role: rules.check_transition("withdraw", s, w, r)
            )
            == code
        )


def test_a_deleted_tutorial_is_named_by_its_title():
    tid = str(ObjectId())
    with pytest.raises(HTTPException) as refused:
        rules.check_items([tid], [tid], {}, "s", AUTHOR, "author", {tid: "Blink"})
    assert "“Blink” has been deleted" in refused.value.detail
    with pytest.raises(HTTPException) as refused:
        rules.check_items([tid], [], {}, "s", AUTHOR, "author")
    assert tid not in refused.value.detail


def test_wrong_status_is_refused():
    assert (
        status_of(
            lambda: rules.check_transition("approve", series("draft"), EDITOR, "editor")
        )
        == 409
    )
    assert (
        status_of(
            lambda: rules.check_transition(
                "publish", series("in_review"), EDITOR, "admin"
            )
        )
        == 409
    )
    assert (
        status_of(
            lambda: rules.check_transition(
                "submit", series("published"), AUTHOR, "author"
            )
        )
        == 409
    )
    rules.check_transition("archive", series("published"), EDITOR, "admin")


def test_only_the_author_editors_and_admins_edit():
    rules.check_may_edit(series(), AUTHOR, "author")
    rules.check_may_edit(series(), EDITOR, "editor")
    assert status_of(lambda: rules.check_may_edit(series(), OTHER, "author")) == 403
    assert status_of(lambda: rules.check_may_edit(series(), AUTHOR, "student")) == 403


def test_tc_ser_09_a_series_needs_a_title_summary_and_a_tutorial_before_review():
    """TC-SER-09: the cover, what readers build, difficulty and track may come later."""
    rules.check_ready_for_review(
        {"title": "AVR Basics", "summary": "Learn", "items": [{"tutorial_id": "x"}]}
    )
    with pytest.raises(HTTPException) as e:
        rules.check_ready_for_review(
            {"title": "AVR Basics", "summary": " ", "items": []}
        )
    assert e.value.status_code == 409
    assert "a summary and at least one tutorial" in e.value.detail


# ── Membership (SER-6, SER-7, SER-10) ────────────────────────────────────────


def test_tc_ser_06_an_author_adds_their_own_tutorials_even_drafts():
    """TC-SER-06: drafts and published tutorials alike."""
    mine = [tutorial("draft"), tutorial("published")]
    ids = [str(t["_id"]) for t in mine]
    rules.check_items(
        ids, [], {str(t["_id"]): t for t in mine}, str(ObjectId()), AUTHOR, "author"
    )


def test_tc_ser_07_a_tutorial_is_in_one_series_at_most():
    """TC-SER-07: a tutorial in another series is refused (409); once each."""
    sid = str(ObjectId())
    taken = tutorial(series_id=ObjectId())
    ours = tutorial(series_id=ObjectId(sid))
    by_id = {str(taken["_id"]): taken, str(ours["_id"]): ours}
    rules.check_items([str(ours["_id"])], [], by_id, sid, AUTHOR, "author")
    assert (
        status_of(
            lambda: rules.check_items(
                [str(taken["_id"])], [], by_id, sid, AUTHOR, "author"
            )
        )
        == 409
    )
    twice = [str(ours["_id"])] * 2
    assert (
        status_of(lambda: rules.check_items(twice, [], by_id, sid, AUTHOR, "author"))
        == 422
    )
    assert (
        status_of(
            lambda: rules.check_items(
                [str(ObjectId())], [], by_id, sid, AUTHOR, "author"
            )
        )
        == 422
    )


def test_tc_ser_12_only_editors_and_admins_add_another_authors_tutorial():
    """TC-SER-12: an author can't add someone else's tutorial; an editor can,
    and the author may then keep it in the series."""
    theirs = tutorial(author=OTHER)
    tid, by_id, sid = str(theirs["_id"]), {str(theirs["_id"]): theirs}, str(ObjectId())
    assert (
        status_of(lambda: rules.check_items([tid], [], by_id, sid, AUTHOR, "author"))
        == 403
    )
    rules.check_items([tid], [], by_id, sid, EDITOR, "editor")
    rules.check_items([tid], [tid], by_id, sid, AUTHOR, "author")


def test_the_version_that_can_reach_readers_keeps_its_tutorials():
    review, approved, published = ObjectId(), ObjectId(), ObjectId()
    wf = {"review_version_id": review, "approved_version_id": approved}
    assert rules.pinned_version_ids(
        series("in_review", workflow=wf, published_version_id=published)
    ) == [review]
    assert rules.pinned_version_ids(series("approved", workflow=wf)) == [approved]
    # After publication the old review and approval pins are only a record.
    assert rules.pinned_version_ids(
        series("published", workflow=wf, published_version_id=published)
    ) == [published]
    assert rules.pinned_version_ids(series("draft", workflow=wf)) == []


# ── What readers see (SER-1, SER-5) ──────────────────────────────────────────


def test_tc_ser_03_unpublished_parts_are_coming_soon_under_the_reviewed_title():
    """TC-SER-03: a part that isn't published has no link and shows the title
    copied into the snapshot, not its draft title now."""
    live = tutorial("published", title="Binary and Hexadecimal", minutes=30)
    draft = tutorial("draft", title="Renamed in the draft", minutes=35)
    content = {
        "items": [
            {"tutorial_id": live["_id"], "title": "Binary"},
            {"tutorial_id": draft["_id"], "title": "AVR Input and Output Ports"},
        ]
    }
    parts = rules.public_parts(
        content, {str(live["_id"]): live, str(draft["_id"]): draft}
    )
    assert [p["available"] for p in parts] == [True, False]
    assert (
        parts[0]["slug"] == live["slug"]
        and parts[0]["title"] == "Binary and Hexadecimal"
    )
    assert (
        parts[1]["slug"] is None and parts[1]["title"] == "AVR Input and Output Ports"
    )
    assert rules.total_minutes(parts) == 65


def test_deleted_and_archived_parts_are_left_out_and_numbering_closes_up():
    gone, archived, live = ObjectId(), tutorial("archived"), tutorial("published")
    content = {
        "items": [
            {"tutorial_id": gone, "title": "Gone"},
            {"tutorial_id": archived["_id"], "title": "Old"},
            {"tutorial_id": live["_id"], "title": "Live"},
        ]
    }
    parts = rules.public_parts(
        content, {str(archived["_id"]): archived, str(live["_id"]): live}
    )
    assert [(p["number"], p["tutorial_id"]) for p in parts] == [(1, str(live["_id"]))]


def test_total_time_is_unknown_without_any_times():
    assert rules.total_minutes([{"read_time_minutes": None}]) is None


def test_listing_copies_the_published_snapshot_for_lists_and_search():
    track = {"_id": ObjectId(), "name": "Microcontrollers"}
    items = [
        {"tutorial_id": ObjectId(), "title": "a"},
        {"tutorial_id": ObjectId(), "title": "b"},
    ]
    li = rules.listing(
        {
            "title": "AVR Basics",
            "summary": "s",
            "difficulty": "beginner",
            "items": items,
        },
        track,
    )
    assert li["category"] == "Microcontrollers" and li["track_id"] == track["_id"]
    assert li["tutorial_count"] == 2 and li["tutorial_ids"] == [
        i["tutorial_id"] for i in items
    ]
    assert rules.listing({"title": "x"}, None)["category"] is None


# ── Requests ─────────────────────────────────────────────────────────────────


def test_tc_ser_05_the_avr_basics_page_fits_the_fields():
    """TC-SER-05: the series page text in scripts/data/avr_basics/REPORT.md."""
    body = SeriesCreate.model_validate(
        {
            "slug": "avr-basics",
            "content": {
                "title": "AVR Basics: Programming the ATtiny2313 in C",
                "summary": "Learn how a microcontroller works by programming one. " * 5,
                "what_you_build": "An ATtiny2313 on a breadboard with eight LEDs, two buttons and a seven-segment display.",
                "difficulty": "beginner",
                "items": [{"tutorial_id": str(ObjectId())} for _ in range(7)],
            },
        }
    )
    assert body.content.cover_asset_id is None and len(body.content.items) == 7


@pytest.mark.parametrize(
    "bad",
    [
        {"slug": "AVR Basics", "content": {"title": "x"}},
        {"slug": "avr--basics", "content": {"title": "x"}},
        {"content": {"title": " "}},
        {"content": {"title": "x", "difficulty": "expert"}},
        {"content": {"title": "x", "items": [{"tutorial_id": "../approve"}]}},
        {"content": {"title": "x", "cover_asset_id": "a/b"}},
    ],
)
def test_requests_are_checked(bad):
    with pytest.raises(ValidationError):
        SeriesCreate(**bad)


def test_a_save_names_the_version_it_started_from():
    with pytest.raises(ValidationError):
        SeriesSave.model_validate({"content": {"title": "x"}})


# ── Claims (SER-7) with a stand-in collection ────────────────────────────────


class Result:
    def __init__(self, n):
        self.modified_count = n


class FakeTutorials:
    def __init__(self, docs):
        self.docs = {d["_id"]: d for d in docs}

    async def update_one(self, query, update):
        doc = self.docs.get(query["_id"])
        if doc is None or doc.get("series_id") is not None:
            return Result(0)
        doc.update(update["$set"])
        return Result(1)

    async def update_many(self, query, update):
        for d in self.docs.values():
            if (
                d["_id"] in query["_id"]["$in"]
                and d.get("series_id") == query["series_id"]
            ):
                d.update(update["$set"])

    async def find_one(self, query, projection=None):
        return self.docs.get(query["_id"])


class FakeDb:
    def __init__(self, docs):
        self.tutorials = FakeTutorials(docs)


def test_tc_ser_08_a_failed_claim_gives_back_what_the_save_took():
    """TC-SER-08: two series can't both claim a tutorial; the loser keeps nothing."""
    sid, other = ObjectId(), ObjectId()
    free, ours, taken = tutorial(), tutorial(series_id=sid), tutorial(series_id=other)
    db = FakeDb([free, ours, taken])
    claimed = asyncio.run(routes._claim(db, sid, [str(free["_id"]), str(ours["_id"])]))
    assert claimed == [free["_id"]] and free["series_id"] == sid
    free["series_id"] = None
    with pytest.raises(HTTPException) as e:
        asyncio.run(routes._claim(db, sid, [str(free["_id"]), str(taken["_id"])]))
    assert e.value.status_code == 409
    assert free["series_id"] is None and taken["series_id"] == other
