# pyright: strict
"""A poll in a published tutorial, and how its votes count (DATA_SCHEMA 5.19)."""

from __future__ import annotations

import json
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any, Literal, TypedDict, cast

import structlog
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from redis.asyncio import Redis
from redis.exceptions import RedisError

log = structlog.get_logger()

type Document = dict[str, Any]
type Visibility = Literal["everyone", "voters", "nobody"]

RESULTS_SECONDS = 30
QUERY_MS = 5_000
# More are refused at save (models/page_tree.py). A poll stored before that has
# its first ones, here and on the page (MAX_POLL_OPTIONS in poll.ts): reading a
# poll is public, and its cost grows with the square of the options.
MAX_OPTIONS = 50


@dataclass(frozen=True)
class Results:
    """What a poll asks and how it stands. `at` is when it was counted, in
    seconds: a vote cast since then isn't in it."""

    options: list[str]
    multiple: bool
    visibility: Visibility
    votes: dict[str, int]
    voters: int
    at: float


class OptionVotes(TypedDict):
    option_id: str
    votes: int


class Totals(TypedDict):
    voters: int
    options: list[OptionVotes]


class PollView(TypedDict):
    my_vote: list[str] | None
    results: Totals | None


def _dicts(value: object) -> list[Document]:
    if not isinstance(value, list):
        return []
    found = cast("list[object]", value)
    return [cast(Document, item) for item in found if isinstance(item, dict)]


def option_ids(props: Document) -> list[str]:
    """The ID of each option, in order. The same rules as `pollOptions` in
    frontend/src/utils/poll.ts; tests/contracts/poll-options.json holds both
    to them.

    The options are stored as texts, which is what the previous release reads,
    with their IDs beside them in `choices`. An option without one (the poll was
    last saved by an older release) gets `o1`, `o2` … by its place. The form that
    replaces both, options with an ID and a text, is read already."""
    options = props.get("options")
    texts = cast("list[object]", options) if isinstance(options, list) else []
    texts = texts[:MAX_OPTIONS]
    choices = _dicts(props.get("choices"))[:MAX_OPTIONS]
    known = [(str(c["id"]), c.get("text")) for c in choices if "id" in c]
    taken = {id_ for id_, _ in known}
    free = list(known)
    ids: list[str] = []
    for place, option in enumerate(texts, start=1):
        if isinstance(option, dict) and "id" in option:
            ids.append(str(cast(Document, option)["id"]))
            continue
        match = next((choice for choice in free if choice[1] == option), None)
        if match:
            free.remove(match)
            ids.append(match[0])
            continue
        while f"o{place}" in taken:
            place += 1
        taken.add(f"o{place}")
        ids.append(f"o{place}")
    return ids


def visibility(props: Document) -> Visibility:
    """Who sees the results. Polls from before the setting only said whether
    someone who has voted does."""
    chosen = props.get("results_visibility")
    if chosen in ("everyone", "voters", "nobody"):
        return chosen
    return "nobody" if props.get("show_results_after") is False else "voters"


def _blocks(blocks: object) -> Iterator[Document]:
    for block in _dicts(blocks):
        yield block
        yield from _blocks(block.get("children"))


async def find_poll(
    db: AsyncDatabase[Document], tutorial_id: ObjectId, block_id: str
) -> Document | None:
    """The settings of a poll that readers can see now."""
    tutorial = await db.tutorials.find_one(
        {"_id": tutorial_id, "status": "published"}, {"published_version_id": 1}
    )
    if tutorial is None:
        return None
    version = await db.versions.find_one(
        {"_id": tutorial.get("published_version_id")}, {"page_tree.layout": 1}
    )
    tree: Document = version["page_tree"] if version else {}
    for block in _blocks(tree.get("layout")):
        if block.get("id") == block_id and block.get("type") == "poll":
            return cast(Document, block.get("props") or {})
    return None


async def _count(
    db: AsyncDatabase[Document], tutorial_id: ObjectId, block_id: str, props: Document
) -> Results:
    ids = option_ids(props)
    at = datetime.now(UTC).timestamp()
    # Votes for an option that the author has removed since aren't shown.
    cast_ = {
        "tutorial_id": tutorial_id,
        "block_id": block_id,
        "option_ids": {"$in": ids},
    }
    cursor = await db.poll_votes.aggregate(
        [
            {"$match": cast_},
            {"$unwind": "$option_ids"},
            {"$match": {"option_ids": {"$in": ids}}},
            {"$group": {"_id": "$option_ids", "votes": {"$sum": 1}}},
        ],
        maxTimeMS=QUERY_MS,
    )
    votes = {row["_id"]: row["votes"] async for row in cursor}
    voters = await db.poll_votes.count_documents(cast_, maxTimeMS=QUERY_MS)
    return Results(
        ids, props.get("multiple") is True, visibility(props), votes, voters, at
    )


def cache_key(tutorial_id: ObjectId, block_id: str) -> str:
    return f"poll:results:{tutorial_id}:{block_id}"


async def results(
    db: AsyncDatabase[Document],
    cache: Redis,
    tutorial_id: ObjectId,
    block_id: str,
    chosen: Sequence[str] = (),
) -> Results | None:
    """The poll and its totals, counted at most every 30 seconds, or when the
    count is from before an option in `chosen` was added. None when readers
    can't see such a poll."""
    key = cache_key(tutorial_id, block_id)
    try:
        if stored := await cache.get(key):
            earlier = Results(**json.loads(stored))
            if set(chosen) <= set(earlier.options):
                return earlier
    except RedisError:
        log.warning("poll_cache_unavailable", exc_info=True)
    props = await find_poll(db, tutorial_id, block_id)
    if props is None:
        return None
    counted = await _count(db, tutorial_id, block_id, props)
    try:
        await cache.set(key, json.dumps(asdict(counted)), ex=RESULTS_SECONDS)
    except RedisError:
        pass  # logged above; it is counted again next time
    return counted


def view(counted: Results, vote: Document | None) -> PollView:
    """What one reader may see. The totals may be older than the reader's own
    vote, which must not seem lost, so it is added."""
    mine: Sequence[str] | None = vote["option_ids"] if vote else None
    shown = [i for i in mine if i in counted.options] if mine is not None else None
    may_see = counted.visibility == "everyone" or (
        counted.visibility == "voters" and shown is not None
    )
    totals: Totals | None = None
    if may_see:
        newer = vote is not None and vote["created_at"].timestamp() >= counted.at
        own = set(shown or []) if newer else set[str]()
        totals = {
            "voters": counted.voters + bool(own),
            "options": [
                {"option_id": i, "votes": counted.votes.get(i, 0) + (i in own)}
                for i in counted.options
            ],
        }
    return {"my_vote": shown, "results": totals}
