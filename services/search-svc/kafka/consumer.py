"""Keeps tutorials.search_text current, through the shared consumer.

Search indexes the published version only (ADR-0009, amending ADR-0016): text
saved after publication, or never reviewed, is not searchable until it is
published or pushed live. A tutorial with no published version has no search
text; search returns published tutorials only anyway.
"""

from bson import ObjectId

from config import settings
from db.mongodb import get_db
from kafka.extract import extract_text
from techlearn_common.consumer import EventConsumer

TOPICS = ["tutorial.saved", "tutorial.published"]


async def _handle(topic: str, payload: dict) -> None:
    tutorial_id = payload.get("tutorial_id")
    if tutorial_id and ObjectId.is_valid(tutorial_id):
        await _update_search_text(tutorial_id)


async def _update_search_text(tutorial_id: str):
    db = get_db()
    tutorial = await db.tutorials.find_one(
        {"_id": ObjectId(tutorial_id)}, {"published_version_id": 1}
    )
    if not tutorial:
        return
    search_text = ""
    if tutorial.get("published_version_id"):
        version = await db.versions.find_one(
            {"_id": tutorial["published_version_id"]}, {"page_tree": 1}
        )
        if version:
            search_text = extract_text(version["page_tree"])
    await db.tutorials.update_one(
        {"_id": tutorial["_id"]},
        {"$set": {"search_text": search_text}},
    )


events = EventConsumer(
    settings.kafka_bootstrap_servers,
    get_db,
    "search-svc",
    TOPICS,
    _handle,
    username=settings.kafka_username,
    password=settings.kafka_password,
)
start = events.start
stop = events.stop
