# pyright: strict
"""Voting in the polls of published tutorials (PRD LRN-5, LRN-6; DATA_SCHEMA
5.19, decision D-7: a reader's first vote is final)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from bson import ObjectId
from fastapi import APIRouter, Depends, Header, HTTPException, Path
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError
from redis.asyncio import Redis

from db.mongodb import get_db
from db.redis import get_cache
from techlearn_common.mongo import object_id
from techlearn_common.problems import Problem
from utils import polls
from utils.auth import get_current_user

router = APIRouter()

type Database = AsyncDatabase[dict[str, Any]]

BlockId = Annotated[str, Path(pattern="^[A-Za-z0-9_-]{1,64}$")]


class Vote(BaseModel):
    option_ids: list[Annotated[str, Field(max_length=64)]] = Field(
        min_length=1, max_length=100
    )


class OptionVotes(BaseModel):
    option_id: str
    votes: int


class PollTotals(BaseModel):
    voters: int
    options: list[OptionVotes]


class PollResponse(BaseModel):
    """`my_vote` is null until the reader has voted; `results` is null when the
    author doesn't show them to this reader."""

    my_vote: list[str] | None
    results: PollTotals | None


def optional_user(authorization: Annotated[str | None, Header()] = None) -> str | None:
    """Who is asking, or None for a reader who isn't signed in. A token that no
    longer works is refused, so that the browser gets a new one."""
    return get_current_user(authorization)[0] if authorization else None


async def _vote_of(
    db: Database, tutorial_id: ObjectId, block_id: str, user_id: str | None
) -> dict[str, Any] | None:
    if user_id is None:
        return None
    return await db.poll_votes.find_one(
        {
            "tutorial_id": tutorial_id,
            "block_id": block_id,
            "user_id": ObjectId(user_id),
        }
    )


@router.get("/{tutorial_id}/polls/{block_id}")
async def get_poll(
    tutorial_id: str,
    block_id: BlockId,
    user_id: Annotated[str | None, Depends(optional_user)],
    db: Annotated[Database, Depends(get_db)],
    cache: Annotated[Redis, Depends(get_cache)],
) -> PollResponse:
    """The reader's own vote, and the totals if the author shows them."""
    tutorial = object_id(tutorial_id)
    counted = await polls.results(db, cache, tutorial, block_id)
    if counted is None:
        raise HTTPException(status_code=404)
    vote = await _vote_of(db, tutorial, block_id, user_id)
    return PollResponse.model_validate(polls.view(counted, vote))


@router.post("/{tutorial_id}/polls/{block_id}/votes", status_code=201)
async def vote(
    tutorial_id: str,
    block_id: BlockId,
    body: Vote,
    current_user: Annotated[tuple[str, str], Depends(get_current_user)],
    db: Annotated[Database, Depends(get_db)],
    cache: Annotated[Redis, Depends(get_cache)],
) -> PollResponse:
    user_id, tutorial = current_user[0], object_id(tutorial_id)
    # As it is now, not as it was when the totals were last counted.
    props = await polls.find_poll(db, tutorial, block_id)
    if props is None:
        raise HTTPException(status_code=404)
    chosen = list(dict.fromkeys(body.option_ids))
    if not set(chosen) <= set(polls.option_ids(props)):
        raise Problem("validation-failed", "This poll doesn't have that option")
    if len(chosen) > 1 and props.get("multiple") is not True:
        raise Problem("validation-failed", "This poll takes one option")

    mine: dict[str, Any] = {
        "tutorial_id": tutorial,
        "block_id": block_id,
        "user_id": ObjectId(user_id),
        "option_ids": chosen,
        "created_at": datetime.now(UTC),
    }
    try:
        await db.poll_votes.insert_one(mine)
    except DuplicateKeyError as exc:
        raise Problem("already-exists", "You have already voted in this poll") from exc

    # Deleting the tutorial or the account deletes its votes. If that happened
    # meanwhile, take this one back; if both are still here, the deletion comes
    # later and removes it (as routers/progress.py does).
    gone = None
    if not await db.users.find_one({"_id": mine["user_id"], "deleted_at": None}, {}):
        gone = 401
    elif not await db.tutorials.find_one({"_id": tutorial}, {"_id": 1}):
        gone = 404
    if gone:
        await db.poll_votes.delete_one({"_id": mine["_id"]})
        raise HTTPException(status_code=gone)

    counted = await polls.results(db, cache, tutorial, block_id, chosen)
    if counted is None:
        raise HTTPException(status_code=404)
    return PollResponse.model_validate(polls.view(counted, mine))
