from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from db.mongodb import get_db
from techlearn_common.mongo import object_id
from techlearn_common.paging import Paging
from utils.auth import get_current_user

router = APIRouter()


# IDs inside a page tree are the author's data: a block's is at most 64
# characters (models/block_props.py), a card's or step's isn't checked there.
BlockId = Annotated[str, Field(pattern="^[A-Za-z0-9_-]{1,64}$")]
ItemId = Annotated[str, Field(min_length=1, max_length=128)]


class ProgressUpdate(BaseModel):
    read_percentage: float = Field(0.0, ge=0.0, le=100.0)
    last_block_id: str | None = Field(None, max_length=128)
    time_spent_seconds: int | None = Field(None, ge=0)


class QuizSubmission(BaseModel):
    quiz_block_id: ItemId
    score: int = Field(..., ge=0)
    max_score: int = Field(..., ge=1)
    passed: bool

    @model_validator(mode="after")
    def score_must_be_possible(self) -> QuizSubmission:
        if self.score > self.max_score:
            raise ValueError("The score can't be higher than max_score")
        return self


class FlashcardUpdate(BaseModel):
    card_id: ItemId
    known: bool = False


class Flashcards(BaseModel):
    known: list[ItemId] = Field(max_length=1000)
    learning: list[ItemId] = Field(max_length=1000)


class ProcedureUpdate(BaseModel):
    step_id: ItemId
    checked: bool = False


def _serialize(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    doc["user_id"] = str(doc["user_id"])
    doc["tutorial_id"] = str(doc["tutorial_id"])
    return doc


async def _take_back_if_gone(db, result, user_id: str, tutorial_id: str) -> None:
    """Deleting a tutorial deletes its readers' progress (DATA_SCHEMA 13.4), and
    deleting an account deletes the person's (13.3). But a reader who still has
    the tutorial open keeps saving, for as long as an access token lasts after
    the account is gone, and the saves here upsert.

    Only an upsert that inserted can bring progress back, so only then are the
    two looked up, and after the write rather than before: if they are still
    there now, a delete comes later and removes this progress with the rest.
    Otherwise the progress just made is removed, and the reader gets a 404 for
    the tutorial or a 401 for the account.
    A record that a failed clean-up left is updated in place, sparing every
    save a lookup; scripts/migrations/0002-tutorial-orphans.py removes it."""
    if result.upserted_id is None:
        return
    if not await db.users.find_one(
        {"_id": ObjectId(user_id), "deleted_at": None}, {"_id": 1}
    ):
        code = 401
    elif not await db.tutorials.find_one({"_id": object_id(tutorial_id)}, {"_id": 1}):
        code = 404
    else:
        return
    await db.progress.delete_one({"_id": result.upserted_id})
    raise HTTPException(status_code=code)


async def _check_published(db, tutorial_id: str) -> None:
    """Only a tutorial that readers can open has progress (DATA-17)."""
    found = await db.tutorials.find_one(
        {"_id": object_id(tutorial_id), "status": "published"}, {"_id": 1}
    )
    if found is None:
        raise HTTPException(status_code=404)


async def _started(db, user_id: str, tutorial_id: str, now: datetime) -> dict:
    """The filter that finds the reader's record of this tutorial, which is made
    if it isn't there yet."""
    await _check_published(db, tutorial_id)
    mine = {"user_id": ObjectId(user_id), "tutorial_id": object_id(tutorial_id)}
    result = await db.progress.update_one(
        mine,
        {
            "$setOnInsert": {
                **mine,
                "read_percentage": 0,
                "started_at": now,
                "last_accessed": now,
                "completed": False,
                "completed_at": None,
                "time_spent_seconds": 0,
            },
        },
        upsert=True,
    )
    await _take_back_if_gone(db, result, user_id, tutorial_id)
    return mine


async def _entry(
    db, mine: dict, results: str, key: str, block_id: str, empty: dict
) -> dict:
    """The filter that finds what the record holds about one block. An empty
    entry is made if there is none, in one step, so that two saves at once (a
    reader ticking quickly) don't make two."""
    await db.progress.update_one(
        {**mine, f"{results}.{key}": {"$ne": block_id}},
        {"$push": {results: {key: block_id, **empty}}},
    )
    return {**mine, f"{results}.{key}": block_id}


def _move(results: str, now: datetime, item: str, to: str | None, of: list[str]):
    """The update that puts `item` in the list `to` of the entry and takes it out
    of the others."""
    update: dict = {"$set": {f"{results}.$.updated_at": now}}
    if to:
        update["$addToSet"] = {f"{results}.$.{to}": item}
    if others := [name for name in of if name != to]:
        update["$pull"] = {f"{results}.$.{name}": item for name in others}
    return update


async def _published(db, ids: set) -> dict:
    """What a learner's list says about these tutorials. One that isn't
    published, or is gone, is left out: its page wouldn't open."""
    if not ids:
        return {}
    found = await db.tutorials.find(
        {"_id": {"$in": list(ids)}, "status": "published"},
        {"slug": 1, "title": 1, "category": 1, "metadata.difficulty": 1},
    ).to_list(length=len(ids))
    return {
        t["_id"]: {
            "slug": t["slug"],
            "title": t["title"],
            "category": t.get("category") or "",
            "difficulty": (t.get("metadata") or {}).get("difficulty"),
        }
        for t in found
    }


@router.get("")
async def list_progress(
    paging: Paging = Depends(),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    docs, total = await paging.find(
        db.progress,
        {"user_id": ObjectId(user_id)},
        [("last_accessed", -1), ("_id", -1)],
    )
    tutorials = await _published(db, {d["tutorial_id"] for d in docs})
    return paging.answer(
        [_serialize({**d, "tutorial": tutorials.get(d["tutorial_id"])}) for d in docs],
        total,
    )


@router.get("/resume")
async def get_resume(
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Returns the most-recently-accessed in-progress tutorial for the current user,
    with enough data to render the homepage resume strip.
    Returns 204 if the user has no progress at all.
    """
    user_id, _ = current_user
    doc = await db.progress.find_one(
        {"user_id": ObjectId(user_id), "completed": False},
        sort=[("last_accessed", -1)],
    )
    if not doc:
        return None

    tut_id = doc.get("tutorial_id")
    tutorial = None
    if tut_id:
        tutorial = await db.tutorials.find_one(
            {"_id": tut_id},
            {"title": 1, "slug": 1, "category": 1},
        )

    return {
        "tutorial_id": str(tut_id) if tut_id else None,
        "slug": tutorial.get("slug") if tutorial else None,
        "title": tutorial.get("title") if tutorial else None,
        "category": tutorial.get("category") if tutorial else None,
        "read_percentage": round(doc.get("read_percentage", 0), 1),
        "last_block_id": doc.get("last_block_id"),
        "last_accessed": doc["last_accessed"].isoformat()
        if doc.get("last_accessed")
        else None,
    }


@router.get("/{tutorial_id}")
async def get_progress(
    tutorial_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    doc = await db.progress.find_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        }
    )
    if not doc:
        raise HTTPException(status_code=404)
    return _serialize(doc)


@router.put("/{tutorial_id}")
async def upsert_progress(
    tutorial_id: str,
    body: ProgressUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    await _check_published(db, tutorial_id)
    now = datetime.now(UTC)
    read_pct = body.read_percentage

    update_fields = {
        "read_percentage": read_pct,
        "last_accessed": now,
        "completed": read_pct >= 100,
    }
    if body.last_block_id is not None:
        update_fields["last_block_id"] = body.last_block_id
    if body.time_spent_seconds is not None:
        update_fields["time_spent_seconds"] = body.time_spent_seconds
    if read_pct >= 100:
        update_fields["completed_at"] = now

    result = await db.progress.update_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        },
        {
            "$set": update_fields,
            "$setOnInsert": {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
                "started_at": now,
                "quiz_results": [],
            },
        },
        upsert=True,
    )
    await _take_back_if_gone(db, result, user_id, tutorial_id)
    return {"updated": result.modified_count > 0 or result.upserted_id is not None}


@router.post("/{tutorial_id}/quiz")
async def submit_quiz(
    tutorial_id: str,
    body: QuizSubmission,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """The browser marks the quiz, so a result is good for self-assessment only."""
    user_id, _ = current_user
    now = datetime.now(UTC)
    outcome = {
        "score": body.score,
        "max_score": body.max_score,
        "passed": body.passed,
        "last_attempt": now,
    }
    mine = await _started(db, user_id, tutorial_id, now)
    entry = await _entry(
        db,
        mine,
        "quiz_results",
        "quiz_block_id",
        body.quiz_block_id,
        {**outcome, "attempts": 0},
    )
    await db.progress.update_one(
        entry,
        {
            "$set": {f"quiz_results.$.{k}": v for k, v in outcome.items()},
            "$inc": {"quiz_results.$.attempts": 1},
        },
    )
    return {"recorded": True, "passed": body.passed}


@router.get("/{tutorial_id}/flashcards/{block_id}/progress")
async def get_flashcard_progress(
    tutorial_id: str,
    block_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    doc = await db.progress.find_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        }
    )
    if not doc:
        raise HTTPException(status_code=404)
    flashcard_data = {}
    for entry in doc.get("flashcard_results", []):
        if entry.get("block_id") == block_id:
            flashcard_data = entry
            break
    return {
        "known": flashcard_data.get("known", []),
        "learning": flashcard_data.get("learning", []),
    }


@router.post("/{tutorial_id}/flashcards/{block_id}/progress")
async def save_flashcard_progress(
    tutorial_id: str,
    block_id: BlockId,
    body: FlashcardUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    now = datetime.now(UTC)
    mine = await _started(db, user_id, tutorial_id, now)
    empty = {"known": [], "learning": [], "updated_at": now}
    await db.progress.update_one(
        await _entry(db, mine, "flashcard_results", "block_id", block_id, empty),
        _move(
            "flashcard_results",
            now,
            body.card_id,
            "known" if body.known else "learning",
            ["known", "learning"],
        ),
    )
    return {"recorded": True}


@router.put("/{tutorial_id}/flashcards/{block_id}/progress")
async def replace_flashcard_progress(
    tutorial_id: str,
    block_id: BlockId,
    body: Flashcards,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    """The whole deck at once: a reader who starts over sends empty lists."""
    user_id, _ = current_user
    now = datetime.now(UTC)
    mine = await _started(db, user_id, tutorial_id, now)
    cards = {"known": body.known, "learning": body.learning, "updated_at": now}
    await db.progress.update_one(
        await _entry(db, mine, "flashcard_results", "block_id", block_id, cards),
        {"$set": {f"flashcard_results.$.{k}": v for k, v in cards.items()}},
    )
    return {"recorded": True}


@router.get("/{tutorial_id}/procedure/{block_id}/progress")
async def get_procedure_progress(
    tutorial_id: str,
    block_id: str,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    doc = await db.progress.find_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        }
    )
    if not doc:
        raise HTTPException(status_code=404)
    procedure_data = {}
    for entry in doc.get("procedure_results", []):
        if entry.get("block_id") == block_id:
            procedure_data = entry
            break
    return {"checked": procedure_data.get("checked", [])}


@router.post("/{tutorial_id}/procedure/{block_id}/progress")
async def save_procedure_progress(
    tutorial_id: str,
    block_id: BlockId,
    body: ProcedureUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    now = datetime.now(UTC)
    mine = await _started(db, user_id, tutorial_id, now)
    empty = {"checked": [], "updated_at": now}
    await db.progress.update_one(
        await _entry(db, mine, "procedure_results", "block_id", block_id, empty),
        _move(
            "procedure_results",
            now,
            body.step_id,
            "checked" if body.checked else None,
            ["checked"],
        ),
    )
    return {"recorded": True}
