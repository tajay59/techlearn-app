"""Who sees a tutorial's drafts and versions, comparing two versions, and
restoring one without losing history (utils/access.py, routers/versions.py,
ADR-0008), with a real MongoDB and Redis."""

from datetime import datetime

import pytest
from bson import ObjectId

pytestmark = pytest.mark.asyncio

TUTORIALS = "/api/v1/tutorials"
STATUSES = ("draft", "in_review", "approved", "published", "archived")


def block(block_id: str, text: str = "Text", **fields) -> dict:
    return {
        "id": block_id,
        "type": "paragraph",
        "display_order": 0,
        "grid": {"x": 0, "y": 0, "w": 12, "h": 2},
        "props": {"text": text},
        **fields,
    }


async def create(api, author) -> str:
    r = await api.post(TUTORIALS, json={"title": "Ohm's law"}, headers=author.headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def lock(api, tutorial_id: str, user) -> None:
    r = await api.post(f"{TUTORIALS}/{tutorial_id}/lock/acquire", headers=user.headers)
    assert r.status_code == 200, r.text


async def put(api, tutorial_id: str, user, *blocks: dict, **fields):
    return await api.put(
        f"{TUTORIALS}/{tutorial_id}/page-tree",
        json={"layout": list(blocks), **fields},
        headers=user.headers,
    )


async def save(api, tutorial_id: str, user, *blocks: dict, **fields) -> str:
    """Save a version; the caller holds the lock."""
    r = await put(api, tutorial_id, user, *blocks, **fields)
    assert r.status_code == 200, r.text
    return r.json()["version_id"]


async def get(api, tutorial_id: str, user, path: str = "", **params):
    return await api.get(
        f"{TUTORIALS}/{tutorial_id}/versions{path}",
        headers=user.headers,
        params=params,
    )


async def restore(api, tutorial_id: str, version_id: str, user):
    return await api.post(
        f"{TUTORIALS}/{tutorial_id}/versions/{version_id}/restore",
        headers=user.headers,
    )


async def stored_versions(db, tutorial_id: str) -> list[dict]:
    return (
        await db.versions.find({"tutorial_id": ObjectId(tutorial_id)})
        .sort("version_number", 1)
        .to_list(None)
    )


@pytest.mark.parametrize("status", STATUSES)
async def test_drafts_are_for_the_author_editors_and_admins_in_every_status(
    api, db, tokens, status
):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    version = await save(api, tutorial_id, author, block("b1"))
    await api.delete(f"{TUTORIALS}/{tutorial_id}/lock/release", headers=author.headers)
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial_id)}, {"$set": {"status": status}}
    )
    reads = (
        "page-tree",
        "versions",
        f"versions/{version}",
        f"versions/compare?v1={version}&v2={version}",
    )
    people = [
        (author, 200),
        (tokens.user("editor"), 200),
        (tokens.user("admin"), 200),
        (tokens.user("author"), 403),
        (tokens.user("viewer"), 403),
        (tokens.user("student"), 403),
        (tokens.user("student", sub=author.id), 403),  # no longer an author
    ]
    for path in reads:
        url = f"{TUTORIALS}/{tutorial_id}/{path}"
        for user, expected in people:
            r = await api.get(url, headers=user.headers)
            assert r.status_code == expected, f"{user.role} {path}"
        assert (await api.get(url)).status_code == 401, path
    for user, expected in people:
        if expected == 403:
            r = await restore(api, tutorial_id, version, user)
            assert r.status_code == 403, user.role


async def test_what_does_not_exist_is_not_found(api, tokens):
    author = tokens.user("author")
    tutorial_id, other = await create(api, author), await create(api, author)
    for t in (tutorial_id, other):
        await lock(api, t, author)
    mine = await save(api, tutorial_id, author, block("b1"))
    others = await save(api, other, author, block("b1"))
    for missing in (str(ObjectId()), "not-an-id"):
        assert (await get(api, missing, author)).status_code == 404
        assert (await restore(api, missing, mine, author)).status_code == 404
    # Another tutorial's version isn't reached through this one.
    for version in (others, str(ObjectId()), "not-an-id"):
        r = await get(api, tutorial_id, author, f"/{version}")
        assert r.status_code == 404
        for v1, v2 in ((mine, version), (version, mine)):
            r = await get(api, tutorial_id, author, "/compare", v1=v1, v2=v2)
            assert r.status_code == 404
        assert (await restore(api, tutorial_id, version, author)).status_code == 404


async def test_versions_are_listed_newest_first_without_their_content(api, tokens):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    assert (await get(api, tutorial_id, author)).json()["data"] == []
    await lock(api, tutorial_id, author)
    first = await save(api, tutorial_id, author, block("b1", "One"))
    second = await save(
        api, tutorial_id, author, block("b1", "Two"), _save_type="manual", _label="Two"
    )
    listed = (await get(api, tutorial_id, author)).json()["data"]
    assert [
        (v["id"], v["version_number"], v["type"], v["label"], v["created_by"])
        for v in listed
    ] == [
        (second, 2, "manual", "Two", author.id),
        (first, 1, "autosave", None, author.id),
    ]
    assert all(v["tutorial_id"] == tutorial_id for v in listed)
    assert not any("page_tree" in v for v in listed)

    one = (await get(api, tutorial_id, author, f"/{first}")).json()
    assert (one["id"], one["tutorial_id"]) == (first, tutorial_id)
    assert one["page_tree"]["layout"][0]["props"] == {"text": "One"}


async def test_compare_names_the_blocks_added_removed_and_changed(api, tokens):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    tabs = {"type": "tabs", "props": {}}
    old = await save(
        api,
        tutorial_id,
        author,
        block("same"),
        block("gone", type="callout"),
        block("text", "Before"),
        block("much"),
        block("tabs", **tabs, children=[block("inner-gone")]),
    )
    new = await save(
        api,
        tutorial_id,
        author,
        block("same"),
        block("text", "After"),
        block(
            "much", "After", type="note", display_order=3, visible=False, style={"a": 1}
        ),
        block("tabs", **tabs, children=[block("inner-new", type="heading")]),
    )
    r = await get(api, tutorial_id, author, "/compare", v1=old, v2=new)
    assert r.status_code == 200, r.text
    result = r.json()
    assert (result["from_version"]["id"], result["to_version"]["id"]) == (old, new)
    assert [result[k]["version_number"] for k in ("from_version", "to_version")] == [
        1,
        2,
    ]
    assert result["stats"] == {"added": 1, "removed": 2, "modified": 3}
    changes = [(c["op"], c["block_id"], c["type"]) for c in result["changes"]]
    assert changes == [
        ("remove", "gone", "callout"),
        ("remove", "inner-gone", "paragraph"),
        ("add", "inner-new", "heading"),
        ("modify", "much", "note"),
        ("modify", "tabs", "tabs"),
        ("modify", "text", "paragraph"),
    ]
    summaries = {c["block_id"]: c["summary"] for c in result["changes"]}
    assert summaries["gone"] == "Removed callout"
    assert summaries["inner-new"] == "Added heading"
    assert summaries["text"] == "Changed props"
    assert summaries["tabs"] == "Changed children"
    assert summaries["much"].endswith("…")  # more than three things changed

    r = await get(api, tutorial_id, author, "/compare", v1=new, v2=new)
    assert (r.json()["changes"], r.json()["stats"]) == (
        [],
        {"added": 0, "removed": 0, "modified": 0},
    )


async def test_restore_adds_a_version_and_keeps_every_earlier_one(api, db, tokens):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    first = await save(api, tutorial_id, author, block("b1", "First"))
    second = await save(api, tutorial_id, author, block("b1", "Second"))
    # Published: readers keep the version that was reviewed.
    await db.tutorials.update_one(
        {"_id": ObjectId(tutorial_id)},
        {"$set": {"status": "published", "published_version_id": ObjectId(second)}},
    )
    before = await stored_versions(db, tutorial_id)

    r = await restore(api, tutorial_id, first, author)
    assert r.status_code == 200, r.text
    new = r.json()["version_id"]
    assert r.json() == {"restored": True, "new_version_number": 3, "version_id": new}

    after = await stored_versions(db, tutorial_id)
    assert after[:2] == before
    assert len(after) == 3 and str(after[2]["_id"]) == new
    assert after[2]["page_tree"] == before[0]["page_tree"]
    assert (after[2]["type"], after[2]["label"], after[2]["created_by"]) == (
        "manual",
        "Restored from v1",
        author.id,
    )
    draft = await api.get(
        f"{TUTORIALS}/{tutorial_id}/page-tree", headers=author.headers
    )
    assert draft.json()["layout"][0]["props"] == {"text": "First"}
    tutorial = await db.tutorials.find_one({"_id": ObjectId(tutorial_id)})
    assert str(tutorial["published_version_id"]) == second


async def test_a_save_over_a_newer_version_is_refused_and_says_whose(api, db, tokens):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)

    async def opened() -> str:
        r = await api.get(
            f"{TUTORIALS}/{tutorial_id}/page-tree", headers=author.headers
        )
        return r.headers["X-Page-Version"]

    assert await opened() == "none"
    first = await save(api, tutorial_id, author, block("b1"), _base_version_id="none")
    assert await opened() == first
    second = await save(api, tutorial_id, author, block("b1"), _base_version_id=first)

    for base in (first, "none", "unknown"):
        r = await put(api, tutorial_id, author, block("b1"), _base_version_id=base)
        problem = r.json()
        assert (r.status_code, problem["type"].rsplit("/")[-1]) == (
            409,
            "edited-meanwhile",
        )
        assert (problem["version_id"], problem["version_number"]) == (second, 2)
        assert problem["saved_by"] == author.id
        assert datetime.fromisoformat(problem["saved_at"]).tzinfo
    versions = await stored_versions(db, tutorial_id)
    assert len(versions) == 2
    assert "base_version_id" not in versions[1]["page_tree"]

    # On top of it after all, and a client that sends none
    await save(api, tutorial_id, author, block("b1"), _base_version_id=second)
    await save(api, tutorial_id, author, block("b1"))


async def test_restore_needs_the_lock(api, db, tokens):
    author, editor = tokens.user("author"), tokens.user("editor")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    version = await save(api, tutorial_id, author, block("b1"))

    r = await restore(api, tutorial_id, version, editor)
    assert (r.status_code, r.json()["detail"]) == (423, "You do not hold the lock")

    await api.delete(f"{TUTORIALS}/{tutorial_id}/lock/release", headers=author.headers)
    r = await restore(api, tutorial_id, version, author)
    assert (r.status_code, r.json()["detail"]) == (
        423,
        "No active lock — acquire lock before restoring",
    )
    assert len(await stored_versions(db, tutorial_id)) == 1


@pytest.mark.parametrize(
    "stored",
    [
        block("b1", type="button", props={"url": "javascript:alert(1)"}),
        block("b1", props={"onclick": "alert(1)"}),
        block("b1", type="sim_physics", props={"src": "https://not-listed.example/"}),
    ],
)
async def test_a_stored_version_that_would_not_save_today_is_not_restored(
    api, db, tokens, stored
):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    result = await db.versions.insert_one(
        {
            "tutorial_id": ObjectId(tutorial_id),
            "version_number": 1,
            "page_tree": {"schema_version": "1.0", "layout": [stored]},
        }
    )
    r = await restore(api, tutorial_id, str(result.inserted_id), author)
    assert r.status_code == 422
    assert r.json()["detail"].startswith("This version can't be restored: ")
    assert len(await stored_versions(db, tutorial_id)) == 1


def nested(levels: int) -> dict:
    tree = block("b0")
    for i in range(1, levels):
        tree = block(f"b{i}", type="accordion", children=[tree])
    return tree


def deep_props(levels: int) -> dict:
    props: dict = {}
    for _ in range(levels):
        props = {"a": props}
    return block("b1", props=props)


def large(characters: int) -> dict:
    return block("b1", "x" * characters)


TOO_DEEP = "nested more than 150 levels"
TOO_LARGE = "too large to save: at most 16 MB"
MONGO_LIMIT = 16 * 1024 * 1024


@pytest.mark.parametrize(
    ("make", "size", "reason"),
    [
        (nested, 90, TOO_DEEP),
        (nested, 400, TOO_DEEP),
        (deep_props, 160, TOO_DEEP),
        (deep_props, 700, TOO_DEEP),
        # Deeper than the error's own encoder can go, if it repeats the page.
        (deep_props, 1_000, TOO_DEEP),
        (deep_props, 2_000, TOO_DEEP),
        # Just over the limit MongoDB answers; well over it, the driver does.
        (large, MONGO_LIMIT, TOO_LARGE),
        (large, MONGO_LIMIT + 8_000, TOO_LARGE),
        (large, MONGO_LIMIT + 300_000, TOO_LARGE),
    ],
)
async def test_a_page_too_deep_or_too_large_to_store_is_refused(
    api, db, tokens, make, size, reason
):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    r = await put(api, tutorial_id, author, make(size))
    assert (r.status_code, reason in r.text) == (422, True), r.text[:300]
    assert await stored_versions(db, tutorial_id) == []


async def test_what_mongodb_can_store_is_saved(api, db, tokens):
    author = tokens.user("author")
    tutorial_id = await create(api, author)
    await lock(api, tutorial_id, author)
    r = await put(api, tutorial_id, author, block("b1", type="blink"))
    assert (r.status_code, "Unknown block type: 'blink'" in r.text) == (422, True)
    assert await stored_versions(db, tutorial_id) == []

    # Just inside the limit, MongoDB stores it.
    for tree in (nested(70), deep_props(145), large(MONGO_LIMIT - 1_000)):
        await save(api, tutorial_id, author, tree)
