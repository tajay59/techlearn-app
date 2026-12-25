"""What a learner's record holds about quizzes, flashcards and procedures (PRD
LRN-2, LRN-7), and what is refused (DATA_SCHEMA DATA-17), with a real MongoDB."""

import asyncio

import pytest
import pytest_asyncio
from bson import ObjectId

pytestmark = pytest.mark.asyncio

QUIZ = {"quiz_block_id": "q1", "score": 2, "max_score": 3, "passed": False}
WRITES = [
    ("PUT", "", {"read_percentage": 40}),
    ("POST", "/quiz", QUIZ),
    ("POST", "/flashcards/b1/progress", {"card_id": "c1", "known": True}),
    ("PUT", "/flashcards/b1/progress", {"known": [], "learning": []}),
    ("POST", "/procedure/b1/progress", {"step_id": "s1", "checked": True}),
]


@pytest_asyncio.fixture
async def reader(db, tokens):
    user = tokens.user("viewer")
    await db.users.insert_one({"_id": ObjectId(user.id), "role": "viewer"})
    return user


@pytest_asyncio.fixture
async def send(api, db, reader):
    """Sends to a published tutorial's progress address."""
    made = await db.tutorials.insert_one({"status": "published", "slug": "t"})

    async def request(method, path, body=None, expect=200):
        url = f"/api/v1/progress/{made.inserted_id}{path}"
        r = await api.request(method, url, json=body, headers=reader.headers)
        assert r.status_code == expect, r.text
        return r.json()

    return request


async def test_flashcards_are_kept(send):
    url = "/flashcards/b1/progress"
    await send("POST", url, {"card_id": "c1", "known": True})
    await send("POST", url, {"card_id": "c2", "known": False})
    assert await send("GET", url) == {"known": ["c1"], "learning": ["c2"]}
    await send("POST", url, {"card_id": "c1", "known": False})
    await send("POST", url, {"card_id": "c2", "known": True})
    assert await send("GET", url) == {"known": ["c2"], "learning": ["c1"]}
    assert await send("GET", "/flashcards/b2/progress") == {"known": [], "learning": []}


async def test_starting_a_deck_over(send):
    url = "/flashcards/b1/progress"
    await send("POST", url, {"card_id": "c1", "known": True})
    await send("PUT", url, {"known": [], "learning": []})
    assert await send("GET", url) == {"known": [], "learning": []}
    await send("PUT", url, {"known": ["c2"], "learning": ["c1"]})
    assert await send("GET", url) == {"known": ["c2"], "learning": ["c1"]}


async def test_procedure_steps_are_kept(send):
    url = "/procedure/b1/progress"
    for step in ("s1", "s2"):
        await send("POST", url, {"step_id": step, "checked": True})
    await send("POST", url, {"step_id": "s1", "checked": False})
    assert await send("GET", url) == {"checked": ["s2"]}


async def test_a_quiz_counts_its_attempts(db, send):
    await send("POST", "/quiz", QUIZ)
    answer = await send("POST", "/quiz", {**QUIZ, "score": 3, "passed": True})
    assert answer == {"recorded": True, "passed": True}
    [result] = (await db.progress.find_one())["quiz_results"]
    assert result.pop("last_attempt")
    assert result == {**QUIZ, "score": 3, "passed": True, "attempts": 2}


async def test_quick_saves_make_one_record_and_lose_nothing(db, send):
    """Ticking several steps in a hurry used to make an entry for each, of
    which only the first was read back."""
    steps = [f"s{n}" for n in range(6)]
    await asyncio.gather(
        *(
            send("POST", "/procedure/b1/progress", {"step_id": s, "checked": True})
            for s in steps
        )
    )
    [entry] = (await db.progress.find_one())["procedure_results"]
    assert sorted(entry["checked"]) == steps


@pytest.mark.parametrize("status", ["draft", "archived", None])
@pytest.mark.parametrize(("method", "path", "body"), WRITES)
async def test_only_a_published_tutorial_has_progress(
    db, send, method, path, body, status
):
    if status:
        await db.tutorials.update_many({}, {"$set": {"status": status}})
    else:
        await db.tutorials.delete_many({})
    await send(method, path, body, expect=404)
    assert await db.progress.count_documents({}) == 0


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/quiz", {**QUIZ, "score": 4}),
        ("POST", "/quiz", {**QUIZ, "quiz_block_id": "q" * 129}),
        ("POST", "/procedure/b1/progress", {"step_id": "s" * 129, "checked": True}),
        ("POST", "/procedure/not plain/progress", {"step_id": "s1", "checked": True}),
        ("POST", "/flashcards/b1/progress", {"card_id": "", "known": True}),
        ("PUT", "/flashcards/b1/progress", {"known": ["c"] * 1001, "learning": []}),
        ("PUT", "", {"read_percentage": 101}),
    ],
)
async def test_an_impossible_record_is_refused(db, send, method, path, body):
    await send(method, path, body, expect=422)
    assert await db.progress.count_documents({}) == 0


@pytest.mark.parametrize(("method", "path", "body"), WRITES)
async def test_a_tutorial_deleted_during_a_save_keeps_no_record(
    api, db, reader, monkeypatch, method, path, body
):
    """The delete lands between the check and the save."""

    async def was_published(*_):
        return None

    monkeypatch.setattr("routers.progress._check_published", was_published)
    r = await api.request(
        method,
        f"/api/v1/progress/{ObjectId()}{path}",
        json=body,
        headers=reader.headers,
    )
    assert r.status_code == 404
    assert await db.progress.count_documents({}) == 0
