from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, field_validator
from pymongo.errors import DuplicateKeyError

from db.mongodb import get_db
from techlearn_common.audit import record
from techlearn_common.mongo import object_id
from techlearn_common.problems import Problem
from utils.auth import get_current_user

router = APIRouter()


class FontPairIn(BaseModel):
    font_a: str
    font_b: str
    score: int

    @field_validator("score")
    @classmethod
    def score_range(cls, v: int) -> int:
        if not 0 <= v <= 100:
            raise ValueError("score must be 0–100")
        return v


class FontPairUpdate(BaseModel):
    score: int

    @field_validator("score")
    @classmethod
    def score_range(cls, v: int) -> int:
        if not 0 <= v <= 100:
            raise ValueError("score must be 0–100")
        return v


def _name(pair: dict) -> str:
    return f"{pair['font_a']} + {pair['font_b']}"


def _out(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


@router.get("")
async def list_pairings(db=Depends(get_db)):
    cursor = db.font_pairings.find({}, {"_id": 1, "font_a": 1, "font_b": 1, "score": 1})
    return [_out(d) async for d in cursor]


@router.post("", status_code=201)
async def create_pairing(
    body: FontPairIn,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    # Canonical order: alphabetical — prevents duplicate entries
    a, b = sorted([body.font_a.strip(), body.font_b.strip()])
    if a == b:
        raise HTTPException(
            status_code=422, detail="font_a and font_b must be different"
        )
    if await db.font_pairings.find_one({"font_a": a, "font_b": b}):
        raise Problem("already-exists", "Pairing already exists")
    try:
        result = await db.font_pairings.insert_one(
            {"font_a": a, "font_b": b, "score": body.score}
        )
    except DuplicateKeyError as exc:  # added by another request since the check
        raise Problem("already-exists", "Pairing already exists") from exc
    doc = await db.font_pairings.find_one({"_id": result.inserted_id})
    await record(
        db,
        current_user,
        "font_pairing.create",
        result.inserted_id,
        name=_name({"font_a": a, "font_b": b}),
    )
    return _out(doc)


@router.patch("/{pairing_id}")
async def update_pairing(
    pairing_id: str = Path(...),
    body: FontPairUpdate = ...,
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    oid = object_id(pairing_id, "Pairing not found")
    before = await db.font_pairings.find_one_and_update(
        {"_id": oid}, {"$set": {"score": body.score}}
    )
    if before is None:
        raise HTTPException(status_code=404, detail="Pairing not found")
    if before.get("score") != body.score:
        await record(
            db,
            current_user,
            "font_pairing.update",
            oid,
            name=_name(before),
            changed_fields=["score"],
        )
    return _out({**before, "score": body.score})


@router.delete("/{pairing_id}", status_code=204)
async def delete_pairing(
    pairing_id: str = Path(...),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    oid = object_id(pairing_id, "Pairing not found")
    deleted = await db.font_pairings.find_one_and_delete({"_id": oid})
    if deleted is None:
        raise HTTPException(status_code=404, detail="Pairing not found")
    await record(db, current_user, "font_pairing.delete", oid, name=_name(deleted))
