from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, field_validator
from pymongo.errors import DuplicateKeyError

from db.mongodb import get_db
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
        raise HTTPException(status_code=409, detail="Pairing already exists")
    try:
        result = await db.font_pairings.insert_one(
            {"font_a": a, "font_b": b, "score": body.score}
        )
    except DuplicateKeyError as exc:  # added by another request since the check
        raise HTTPException(status_code=409, detail="Pairing already exists") from exc
    doc = await db.font_pairings.find_one({"_id": result.inserted_id})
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
    try:
        oid = ObjectId(pairing_id)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Invalid id") from exc
    result = await db.font_pairings.update_one(
        {"_id": oid}, {"$set": {"score": body.score}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Pairing not found")
    doc = await db.font_pairings.find_one({"_id": oid})
    return _out(doc)


@router.delete("/{pairing_id}", status_code=204)
async def delete_pairing(
    pairing_id: str = Path(...),
    current_user: tuple = Depends(get_current_user),
    db=Depends(get_db),
):
    _, role = current_user
    if role != "admin":
        raise HTTPException(status_code=403)
    try:
        oid = ObjectId(pairing_id)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Invalid id") from exc
    result = await db.font_pairings.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Pairing not found")
