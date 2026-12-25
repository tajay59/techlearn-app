from datetime import UTC, datetime

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from db.mongodb import get_db
from techlearn_common.mongo import object_id
from techlearn_common.paging import Paging
from utils.auth import get_current_user

router = APIRouter()


class ProgressUpdate(BaseModel):
    read_percentage: float = Field(0.0, ge=0.0, le=100.0)
    last_block_id: str | None = None
    time_spent_seconds: int | None = Field(None, ge=0)


class QuizSubmission(BaseModel):
    quiz_block_id: str
    score: int = Field(..., ge=0)
    max_score: int = Field(..., ge=1)
    passed: bool


class FlashcardUpdate(BaseModel):
    card_id: str
    known: bool = False


class ProcedureUpdate(BaseModel):
    step_id: str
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
    user_id, _ = current_user
    now = datetime.now(UTC)

    result = await db.progress.update_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        },
        {
            "$setOnInsert": {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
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

    doc = await db.progress.find_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
            "quiz_results.quiz_block_id": body.quiz_block_id,
        }
    )

    if doc:
        await db.progress.update_one(
            {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
                "quiz_results.quiz_block_id": body.quiz_block_id,
            },
            {
                "$set": {
                    "quiz_results.$.score": body.score,
                    "quiz_results.$.max_score": body.max_score,
                    "quiz_results.$.passed": body.passed,
                    "quiz_results.$.last_attempt": now,
                },
                "$inc": {"quiz_results.$.attempts": 1},
            },
        )
    else:
        await db.progress.update_one(
            {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
            },
            {
                "$push": {
                    "quiz_results": {
                        "quiz_block_id": body.quiz_block_id,
                        "score": body.score,
                        "max_score": body.max_score,
                        "passed": body.passed,
                        "attempts": 1,
                        "last_attempt": now,
                    }
                }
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
    block_id: str,
    body: FlashcardUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    now = datetime.now(UTC)

    result = await db.progress.update_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        },
        {
            "$setOnInsert": {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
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

    doc = await db.progress.find_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
            "flashcard_results.block_id": block_id,
        }
    )

    if doc:
        if body.known:
            await db.progress.update_one(
                {
                    "user_id": ObjectId(user_id),
                    "tutorial_id": object_id(tutorial_id),
                    "flashcard_results.block_id": block_id,
                },
                {
                    "$addToSet": {"flashcard_results.$.known": body.card_id},
                    "$pull": {"flashcard_results.$.learning": body.card_id},
                    "$set": {"flashcard_results.$.updated_at": now},
                },
            )
        else:
            await db.progress.update_one(
                {
                    "user_id": ObjectId(user_id),
                    "tutorial_id": object_id(tutorial_id),
                    "flashcard_results.block_id": block_id,
                },
                {
                    "$addToSet": {"flashcard_results.$.learning": body.card_id},
                    "$pull": {"flashcard_results.$.known": body.card_id},
                    "$set": {"flashcard_results.$.updated_at": now},
                },
            )
    else:
        entry = {
            "block_id": block_id,
            "known": [body.card_id] if body.known else [],
            "learning": [] if body.known else [body.card_id],
            "updated_at": now,
        }
        await db.progress.update_one(
            {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
            },
            {"$push": {"flashcard_results": entry}},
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
    block_id: str,
    body: ProcedureUpdate,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    user_id, _ = current_user
    now = datetime.now(UTC)

    result = await db.progress.update_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
        },
        {
            "$setOnInsert": {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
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

    doc = await db.progress.find_one(
        {
            "user_id": ObjectId(user_id),
            "tutorial_id": object_id(tutorial_id),
            "procedure_results.block_id": block_id,
        }
    )

    if doc:
        if body.checked:
            await db.progress.update_one(
                {
                    "user_id": ObjectId(user_id),
                    "tutorial_id": object_id(tutorial_id),
                    "procedure_results.block_id": block_id,
                },
                {
                    "$addToSet": {"procedure_results.$.checked": body.step_id},
                    "$set": {"procedure_results.$.updated_at": now},
                },
            )
        else:
            await db.progress.update_one(
                {
                    "user_id": ObjectId(user_id),
                    "tutorial_id": object_id(tutorial_id),
                    "procedure_results.block_id": block_id,
                },
                {
                    "$pull": {"procedure_results.$.checked": body.step_id},
                    "$set": {"procedure_results.$.updated_at": now},
                },
            )
    else:
        entry = {
            "block_id": block_id,
            "checked": [body.step_id] if body.checked else [],
            "updated_at": now,
        }
        await db.progress.update_one(
            {
                "user_id": ObjectId(user_id),
                "tutorial_id": object_id(tutorial_id),
            },
            {"$push": {"procedure_results": entry}},
        )

    return {"recorded": True}
