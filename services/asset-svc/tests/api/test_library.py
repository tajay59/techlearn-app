"""The media library (PRD MED-6): the list, search, tags, details, where a
file is used, the trash and the storage used."""

import json
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from bson import ObjectId
from samples import ASSETS, add_asset, pdf, purge, to_trash, uploaded

from config import settings
from techlearn_common.testing import any_redis

pytestmark = pytest.mark.asyncio

GB = 1024**3


async def listed(api, user, **params) -> dict:
    r = await api.get(ASSETS, params=params, headers=user.headers)
    assert r.status_code == 200, r.text
    return r.json()


async def names(api, user, **params) -> list[str]:
    return [a["original_name"] for a in (await listed(api, user, **params))["data"]]


async def pages(api, user, **params) -> list[list[str]]:
    """Every page of the list, following the cursors. The total stays that of
    the whole list."""
    found, cursor = [], {}
    total = (await listed(api, user, **params))["meta"]["total"]
    while True:
        page = await listed(api, user, **params, **cursor)
        assert page["meta"]["total"] == total
        found.append([a["id"] for a in page["data"]])
        if page["meta"]["next_cursor"] is None:
            return found
        cursor = {"cursor": page["meta"]["next_cursor"]}


@pytest_asyncio.fixture
async def library(db, stored) -> dict[str, dict]:
    """Four files of different kinds, uploaded an hour apart, oldest first."""
    start = datetime(2026, 3, 1, 12, tzinfo=UTC)
    files = [
        ("board wiring.png", {"asset_type": "image", "size_bytes": 300}),
        ("Lab tour.mp4", {"asset_type": "video", "size_bytes": 900}),
        ("resistor codes.pdf", {"asset_type": "pdf", "size_bytes": 100}),
        ("wiring guide.pdf", {"asset_type": "pdf", "size_bytes": 200}),
    ]
    return {
        name: await add_asset(
            db,
            stored.assets,
            original_name=name,
            uploaded_at=start + timedelta(hours=n),
            **fields,
        )
        for n, (name, fields) in enumerate(files)
    }


# ---------------------------------------------------------------- the list


async def test_authors_see_their_own_files_and_editors_everyones(
    api, db, stored, tokens
):
    author = tokens.user("author")
    await add_asset(db, stored.assets, author.id, original_name="mine")
    await add_asset(db, stored.assets, original_name="theirs")
    trashed = {"deleted_at": datetime.now(UTC)}
    await add_asset(db, stored.assets, author.id, original_name="binned", **trashed)

    page = await listed(api, author)
    assert ([a["original_name"] for a in page["data"]], page["meta"]["total"]) == (
        ["mine"],
        1,
    )
    for role in ("editor", "admin"):
        page = await listed(api, tokens.user(role))
        assert {a["original_name"] for a in page["data"]} == {"mine", "theirs"}
        assert page["meta"]["total"] == 2


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        (None, ["wiring guide.pdf", "resistor codes.pdf", "Lab tour.mp4", "board wiring.png"]),
        ("nonsense", ["wiring guide.pdf", "resistor codes.pdf", "Lab tour.mp4", "board wiring.png"]),
        ("newest", ["wiring guide.pdf", "resistor codes.pdf", "Lab tour.mp4", "board wiring.png"]),
        ("oldest", ["board wiring.png", "Lab tour.mp4", "resistor codes.pdf", "wiring guide.pdf"]),
        ("largest", ["Lab tour.mp4", "board wiring.png", "wiring guide.pdf", "resistor codes.pdf"]),
        ("smallest", ["resistor codes.pdf", "wiring guide.pdf", "board wiring.png", "Lab tour.mp4"]),
        ("name", ["board wiring.png", "Lab tour.mp4", "resistor codes.pdf", "wiring guide.pdf"]),
    ],
)  # fmt: skip
async def test_each_order_holds_across_pages(api, library, tokens, sort, expected):
    editor = tokens.user("editor")
    params = {"sort": sort} if sort else {}
    assert await names(api, editor, **params) == expected
    found = await pages(api, editor, per_page=2, **params)
    ids = {doc["_id"]: name for name, doc in library.items()}
    assert [[ids[i] for i in page] for page in found] == [expected[:2], expected[2:]]
    assert (await listed(api, editor, per_page=2, **params))["meta"]["total"] == 4


@pytest.mark.parametrize("sort", ["largest", "smallest", "name"])
async def test_files_alike_are_each_listed_once_across_pages(
    api, db, stored, tokens, sort
):
    ids = [(await add_asset(db, stored.assets))["_id"] for _ in range(25)]
    found = await pages(api, tokens.user("editor"), per_page=4, sort=sort)
    assert sorted(i for page in found for i in page) == sorted(ids)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"type": "image"}, {"board wiring.png"}),
        ({"type": "video"}, {"Lab tour.mp4"}),
        ({"type": "pdf"}, {"resistor codes.pdf", "wiring guide.pdf"}),
        ({"q": "WIRING"}, {"board wiring.png", "wiring guide.pdf"}),
        ({"q": "wiring", "type": "pdf"}, {"wiring guide.pdf"}),
        ({"q": "transistor"}, set()),
        ({"q": "wir pdf"}, {"wiring guide.pdf"}),  # each word, and part of one
        ({"q": "breadboard"}, {"Lab tour.mp4"}),  # its description
        ({"q": "benc"}, {"Lab tour.mp4", "wiring guide.pdf"}),  # a tag
        ({"q": "w.ring"}, set()),
        ({"q": "("}, set()),
        ({"tag": " bench "}, {"Lab tour.mp4", "wiring guide.pdf"}),
        ({"tag": "ben"}, set()),
        ({"purpose": "product"}, {"resistor codes.pdf"}),
    ],
)
async def test_filters_and_search(api, db, library, tokens, params, expected):
    for name in ("Lab tour.mp4", "wiring guide.pdf"):
        await db.assets.update_one(
            {"original_name": name}, {"$set": {"tags": ["bench"]}}
        )
    await db.assets.update_one(
        {"original_name": "resistor codes.pdf"}, {"$set": {"purpose": "product"}}
    )
    await db.assets.update_one(
        {"original_name": "Lab tour.mp4"}, {"$set": {"alt_text": "A Breadboard"}}
    )
    page = await listed(api, tokens.user("editor"), **params)
    assert {a["original_name"] for a in page["data"]} == expected
    assert page["meta"]["total"] == len(expected)


@pytest.mark.parametrize(
    "params", [{"type": "exe"}, {"q": " "}, {"tag": " "}, {"purpose": " "}]
)
async def test_a_filter_that_says_nothing_is_ignored(api, library, tokens, params):
    assert len(await names(api, tokens.user("editor"), **params)) == 4


async def test_what_a_listed_file_carries(api, db, library, tokens):
    video = library["Lab tour.mp4"]["_id"]
    for block in ("b1", "b2"):
        await db.asset_refs.insert_one(
            {"asset_id": video, "tutorial_id": "t", "block_id": block}
        )
    page = await listed(api, tokens.user("editor"))
    by_name = {a["original_name"]: a for a in page["data"]}
    assert by_name["Lab tour.mp4"]["ref_count"] == 2
    assert by_name["board wiring.png"]["ref_count"] == 0
    assert by_name["Lab tour.mp4"]["public_url"] == f"/media/{video}"
    assert "_refs" not in by_name["Lab tour.mp4"]


@pytest.mark.parametrize(
    "params",
    [
        {"cursor": "yesterday"},
        {"cursor": "10", "sort": "oldest"},
        {"cursor": "2026-03-01T12:00:00", "sort": "largest"},
        {"cursor": "-1", "sort": "largest"},
        {"cursor": "9" * 30, "sort": "name"},
    ],
)
async def test_a_cursor_that_is_none_is_refused(api, library, tokens, params):
    r = await api.get(ASSETS, params=params, headers=tokens.user("editor").headers)
    assert (r.status_code, r.json()["detail"]) == (400, "Invalid cursor")


async def test_a_page_holds_1_to_100_files(api, tokens):
    editor = tokens.user("editor")
    for per_page, status in ((0, 422), (1, 200), (100, 200), (101, 422)):
        r = await api.get(ASSETS, params={"per_page": per_page}, headers=editor.headers)
        assert r.status_code == status, per_page


async def test_an_empty_library(api, tokens):
    assert await listed(api, tokens.user("editor")) == {
        "data": [],
        "meta": {"total": 0, "next_cursor": None},
    }


# ---------------------------------------------------------------- one file


async def test_one_files_record(api, db, stored, tokens):
    author = tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    await db.asset_refs.insert_one(
        {"asset_id": doc["_id"], "tutorial_id": "t", "block_id": "b"}
    )
    r = await api.get(f"{ASSETS}/{doc['_id']}", headers=author.headers)
    assert r.status_code == 200
    body = r.json()
    assert (body["id"], body["original_name"]) == (doc["_id"], "notes.pdf")
    assert (body["ref_count"], body["public_url"]) == (1, f"/media/{doc['_id']}")
    assert "_id" not in body


async def test_changing_a_files_details(api, db, stored, tokens):
    author = tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    before = await db.assets.find_one({"_id": doc["_id"]})

    async def patch(**body):
        r = await api.patch(f"{ASSETS}/{doc['_id']}", json=body, headers=author.headers)
        return r.status_code, await db.assets.find_one({"_id": doc["_id"]})

    changes = {
        "alt_text": "A breadboard",
        "original_name": "Breadboard.pdf",
        "focal_x": 0.25,
        "focal_y": 1.0,
        "purpose": "product",
    }
    assert await patch(**{**changes, "original_name": " Breadboard.pdf "}) == (
        200,
        {**before, **changes},
    )
    # Only what is sent changes, a name can't be blanked, and a zero counts.
    after = {**before, **changes, "alt_text": "", "focal_x": 0.0}
    assert await patch(alt_text="", original_name="  ", focal_x=0) == (200, after)
    assert await patch() == (200, after)
    for refused in (
        {"purpose": "advert"},
        {"alt_text": "x" * 501},
        {"original_name": "x" * 256},
        {"focal_x": 1.1},
        {"focal_y": -0.1},
    ):
        body = {"alt_text": "Changed", **refused}
        assert await patch(**body) == (422, after), refused


# ---------------------------------------------------------------- tags


async def test_tags_are_kept_once_in_lower_case(api, db, stored, tokens):
    author, editor = tokens.user("author"), tokens.user("editor")
    doc = await add_asset(db, stored.assets, author.id)
    url = f"{ASSETS}/{doc['_id']}/tags"

    async def tags():
        return (await db.assets.find_one({"_id": doc["_id"]}))["tags"]

    for tag in (" Wiring ", "wiring", "Bench"):
        r = await api.post(url, json={"tag": tag}, headers=author.headers)
        assert r.status_code == 200
    assert await tags() == ["wiring", "bench"]
    for tag in ("", "   ", "x" * 65):
        r = await api.post(url, json={"tag": tag}, headers=author.headers)
        assert r.status_code == 422, repr(tag)
    assert await tags() == ["wiring", "bench"]

    other = await add_asset(db, stored.assets, tags=["zener", "bench"])
    await add_asset(db, stored.assets, tags=["gone"], deleted_at=datetime.now(UTC))
    r = await api.get(f"{ASSETS}/tags", headers=editor.headers)
    assert r.json() == {"tags": ["bench", "wiring", "zener"]}

    r = await api.delete(f"{url}/BENCH", headers=author.headers)
    assert (r.status_code, await tags()) == (200, ["wiring"])
    assert (await db.assets.find_one({"_id": other["_id"]}))["tags"] == [
        "zener",
        "bench",
    ]


# ---------------------------------------------------------------- where a file is used


async def use(api, db, asset_id: str, user, *titles: str) -> dict[str, str]:
    """Tutorials that use the file, each in two blocks: {title: id}."""
    ids = {}
    for title in titles:
        tutorial = {"_id": ObjectId(), "title": title, "status": "published"}
        tutorial["slug"] = title.lower().replace(" ", "-")
        await db.tutorials.insert_one(tutorial)
        ids[title] = str(tutorial["_id"])
        for block in ("b1", "b2"):
            r = await api.post(
                f"{ASSETS}/{asset_id}/ref",
                json={"tutorial_id": ids[title], "block_id": block, "field": "src"},
                headers=user.headers,
            )
            assert r.status_code == 200
    return ids


async def test_the_tutorials_that_use_a_file(api, db, stored, tokens):
    editor = tokens.user("editor")
    doc, unused = [await add_asset(db, stored.assets) for _ in range(2)]
    ids = await use(api, db, doc["_id"], editor, "Ohms law", "LED basics")
    # Picking the same file for the same block again records it once.
    await api.post(
        f"{ASSETS}/{doc['_id']}/ref",
        json={"tutorial_id": ids["Ohms law"], "block_id": "b1", "field": "src"},
        headers=editor.headers,
    )
    assert await db.asset_refs.count_documents({}) == 4

    r = await api.get(f"{ASSETS}/{doc['_id']}/refs", headers=editor.headers)
    assert sorted(r.json()["refs"], key=lambda t: t["slug"]) == [
        {
            "tutorial_id": ids[title],
            "title": title,
            "slug": slug,
            "status": "published",
            "block_id": "b1",
            "field": "src",
        }
        for title, slug in (("LED basics", "led-basics"), ("Ohms law", "ohms-law"))
    ]
    r = await api.get(f"{ASSETS}/{unused['_id']}/refs", headers=editor.headers)
    assert r.json() == {"refs": []}


async def test_a_use_needs_a_file_and_a_tutorial_that_exist(api, db, stored, tokens):
    author = tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    made = await db.tutorials.insert_one({"title": "Mine", "author_id": author.id})
    mine = str(made.inserted_id)

    async def record(asset_id: str, **body: str) -> int:
        use = {"tutorial_id": mine, "block_id": "b", **body}
        r = await api.post(f"{ASSETS}/{asset_id}/ref", json=use, headers=author.headers)
        return r.status_code

    assert await record("no-such-file") == 404
    for gone in (str(ObjectId()), "not an id"):
        assert await record(doc["_id"], tutorial_id=gone) == 404
    assert await record(doc["_id"], block_id="b" * 65) == 422
    assert await record(doc["_id"], field="f" * 65) == 422
    assert await db.asset_refs.count_documents({}) == 0
    assert await record(doc["_id"]) == 200


async def test_a_use_by_a_tutorial_that_is_gone(api, db, stored, tokens):
    """Deleting a tutorial leaves its uses behind (Data Schema 13.4)."""
    editor = tokens.user("editor")
    doc = await add_asset(db, stored.assets)
    for tutorial_id in (str(ObjectId()), "not an id"):
        await db.asset_refs.insert_one(
            {"asset_id": doc["_id"], "tutorial_id": tutorial_id, "block_id": "b"}
        )
    r = await api.get(f"{ASSETS}/{doc['_id']}/refs", headers=editor.headers)
    assert [(t["title"], t["slug"], t["status"]) for t in r.json()["refs"]] == [
        ("Untitled", "", "draft")
    ] * 2


# ---------------------------------------------------------------- the trash


async def test_a_file_in_use_goes_to_the_trash_only_when_forced(
    api, db, stored, tokens
):
    editor = tokens.user("editor")
    doc = await add_asset(db, stored.assets)
    ids = await use(api, db, doc["_id"], editor, "Ohms law")
    url = f"{ASSETS}/{doc['_id']}"

    r = await api.delete(url, headers=editor.headers)
    problem = r.json()
    assert (r.status_code, problem["places"]) == (409, [])
    assert problem["tutorials"] == [{"id": ids["Ohms law"], "title": "Ohms law"}]
    assert (await db.assets.find_one({"_id": doc["_id"]}))["deleted_at"] is None

    r = await api.delete(url, params={"force": "true"}, headers=editor.headers)
    assert r.status_code == 204
    trashed = await db.assets.find_one({"_id": doc["_id"]})
    assert trashed["deleted_at"] is not None
    assert trashed["deleted_by"] == editor.id


async def test_into_the_trash_and_back(api, db, stored, tokens):
    editor, admin = tokens.user("editor"), tokens.user("admin")
    asset_id = await uploaded(api, editor, pdf(), "a.pdf")
    files = stored.all()
    before = await db.assets.find_one({"_id": asset_id})
    assert (await api.get(f"/media/{asset_id}")).status_code == 200

    async def trash():
        r = await api.get(f"{ASSETS}/trash", headers=admin.headers)
        return [(a["id"], a["public_url"]) for a in r.json()["data"]]

    r = await api.post(f"{ASSETS}/{asset_id}/restore", headers=admin.headers)
    assert (r.status_code, r.json()["detail"]) == (400, "Asset is not in trash")
    assert await trash() == []

    await to_trash(api, asset_id, editor)
    assert await trash() == [(asset_id, f"/media/{asset_id}")]
    assert await names(api, editor) == []
    assert stored.all() == files
    for method, path in (
        ("GET", f"/media/{asset_id}"),
        ("GET", f"{ASSETS}/{asset_id}"),
        ("GET", f"{ASSETS}/{asset_id}/serve"),
        ("DELETE", f"{ASSETS}/{asset_id}"),
        ("DELETE", f"{ASSETS}/{asset_id}/tags/x"),
    ):
        r = await api.request(method, path, headers=admin.headers)
        assert r.status_code == 404, (method, path)
    r = await api.post(
        f"{ASSETS}/{asset_id}/tags", json={"tag": "x"}, headers=admin.headers
    )
    assert r.status_code == 404

    r = await api.post(f"{ASSETS}/{asset_id}/restore", headers=admin.headers)
    assert r.status_code == 200
    assert await db.assets.find_one({"_id": asset_id}) == before
    assert await trash() == []
    assert (await api.get(f"/media/{asset_id}")).content == pdf()


async def test_the_trash_lists_the_latest_first(api, db, stored, tokens):
    now = datetime.now(UTC)
    ids = [
        (await add_asset(db, stored.assets, deleted_at=now - timedelta(hours=h)))["_id"]
        for h in (2, 1, 3)
    ]
    r = await api.get(f"{ASSETS}/trash", headers=tokens.user("admin").headers)
    assert [a["id"] for a in r.json()["data"]] == [ids[1], ids[0], ids[2]]


async def test_deleting_for_good_removes_the_uses_of_that_file_only(
    api, db, stored, tokens
):
    admin = tokens.user("admin")
    doc = await add_asset(db, stored.assets, deleted_at=datetime.now(UTC))
    for asset_id in (doc["_id"], "another"):
        await db.asset_refs.insert_one(
            {"asset_id": asset_id, "tutorial_id": "t", "block_id": "b"}
        )
    assert (await purge(api, doc["_id"], admin)).status_code == 204
    assert await db.asset_refs.distinct("asset_id") == ["another"]
    assert stored.all() == set()


async def test_many_files_stay_when_one_is_in_use_unless_forced(
    api, db, stored, tokens
):
    editor = tokens.user("editor")
    used, picked, free = [(await add_asset(db, stored.assets))["_id"] for _ in range(3)]
    made = await db.tutorials.insert_one({"title": "Ohms law", "status": "published"})
    await db.versions.insert_one(
        {"tutorial_id": made.inserted_id, "page_tree": page_with(used), "version": 1}
    )
    await db.tracks.insert_one({"name": "Power", "cover": used})
    await db.asset_refs.insert_one(
        {"asset_id": picked, "tutorial_id": str(ObjectId()), "block_id": "b"}
    )

    async def bulk(ids, **more):
        return await api.post(
            f"{ASSETS}/bulk-delete", json={"ids": ids, **more}, headers=editor.headers
        )

    r = await bulk([free, used, picked])
    problem = r.json()
    assert (r.status_code, problem["places"]) == (409, ["a track"])
    assert problem["type"].endswith("/file-in-use")
    assert problem["asset_ids"] == sorted([used, picked])
    assert problem["tutorials"] == [{"id": str(made.inserted_id), "title": "Ohms law"}]
    assert await db.assets.count_documents({"deleted_at": None}) == 3

    assert (await bulk([free])).json() == {"deleted": 1}
    # What is in the trash already is no reason to refuse.
    assert (await bulk([used], force=True)).json() == {"deleted": 1}
    assert (await bulk([used])).json() == {"deleted": 0}
    assert (await bulk([picked], force=True)).json() == {"deleted": 1}


async def test_moving_many_files_to_the_trash(api, db, stored, tokens):
    editor = tokens.user("editor")
    long_ago = datetime(2026, 1, 1, tzinfo=UTC)
    one, two, kept = [(await add_asset(db, stored.assets))["_id"] for _ in range(3)]
    already = await add_asset(
        db, stored.assets, deleted_at=long_ago, deleted_by="someone"
    )

    async def bulk(ids):
        return await api.post(
            f"{ASSETS}/bulk-delete", json={"ids": ids}, headers=editor.headers
        )

    r = await bulk([one, two, already["_id"], "no-such-file"])
    assert (r.status_code, r.json()) == (200, {"deleted": 2})
    docs = {d["_id"]: d async for d in db.assets.find({})}
    assert {docs[i]["deleted_by"] for i in (one, two)} == {editor.id}
    assert docs[kept]["deleted_at"] is None
    # What was in the trash already keeps its date, which decides the purge.
    assert (docs[already["_id"]]["deleted_at"], docs[already["_id"]]["deleted_by"]) == (
        long_ago,
        "someone",
    )
    assert (await bulk([])).status_code == 422
    assert (await bulk(["x"] * 201)).status_code == 422


# ---------------------------------------------------------------- storage used


async def test_the_storage_used(api, db, stored, tokens, monkeypatch):
    monkeypatch.setattr(settings, "storage_quota_gb", 2.5)
    admin = tokens.user("admin")

    async def used():
        r = await api.get(f"{ASSETS}/usage", headers=admin.headers)
        assert (r.json()["quota_gb"], r.json()["quota_bytes"]) == (2.5, int(2.5 * GB))
        return r.json()["used_bytes"]

    assert await used() == 0
    # An upload counts at once; other changes within a minute.
    await uploaded(api, admin, pdf())
    assert await used() == len(pdf())
    await add_asset(db, stored.assets, size_bytes=1000)
    await add_asset(db, stored.assets, size_bytes=50, deleted_at=datetime.now(UTC))
    assert await used() == len(pdf())
    async with any_redis() as redis:
        assert 0 < await redis.ttl("assets:quota:used_bytes") <= 60
        await redis.delete("assets:quota:used_bytes")
    assert await used() == len(pdf()) + 1000


async def test_listing_is_limited_to_120_a_minute(api, tokens):
    editor = tokens.user("editor")
    for _ in range(120):
        assert (await api.get(ASSETS, headers=editor.headers)).status_code == 200
    r = await api.get(ASSETS, headers=editor.headers)
    assert (r.status_code, r.headers["Retry-After"]) == (429, "60")
    assert await names(api, tokens.user("editor")) == []


# ---------------------------------------------------------------- authors and the trash


async def trash_it(api, asset_id: str, user, **params):
    return await api.delete(f"{ASSETS}/{asset_id}", params=params, headers=user.headers)


async def test_an_author_moves_an_unused_file_to_the_trash(api, db, stored, tokens):
    author = tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    # Picked once, which the browser recorded, but no saved page has it.
    await db.asset_refs.insert_one(
        {"asset_id": doc["_id"], "tutorial_id": "t", "block_id": "b"}
    )
    assert (await trash_it(api, doc["_id"], author)).status_code == 204
    trashed = await db.assets.find_one({"_id": doc["_id"]})
    assert trashed["deleted_by"] == author.id


async def test_the_room_of_a_trashed_file_is_free_at_once(
    api, db, stored, tokens, monkeypatch
):
    from config import settings

    author = tokens.user("author")
    data = pdf(b"x" * 600_000)
    monkeypatch.setattr(settings, "storage_quota_per_user_gb", 1_000_000 / 1024**3)
    first = await uploaded(api, author, data, "a.pdf")
    more = {"files": {"file": ("b.pdf", data + b"y")}, "headers": author.headers}
    assert (await api.post(ASSETS, **more)).status_code == 507
    assert (await trash_it(api, first, author)).status_code == 204
    assert (await api.post(ASSETS, **more)).status_code == 202


def page_with(value: str) -> dict:
    inner = {"type": "image", "props": {"slides": [{"src": value}]}, "children": []}
    return {"layout": [{"type": "tabs", "props": {}, "children": [inner]}]}


@pytest.mark.parametrize("value", ["{id}", "/media/{id}?variant=w640"])
async def test_an_author_cannot_trash_a_file_that_a_kept_version_uses(
    api, db, stored, tokens, value
):
    author, other = tokens.user("author"), tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    ids = []
    for title, owner, state in (
        ("Mine", author, "draft"),
        ("Theirs, published", other, "published"),
        ("Their secret draft", other, "draft"),
    ):
        made = await db.tutorials.insert_one(
            {"title": title, "author_id": ObjectId(owner.id), "status": state}
        )
        ids.append(made.inserted_id)
        page = page_with(value.replace("{id}", doc["_id"]))
        await db.versions.insert_many(
            [
                {"tutorial_id": ids[-1], "page_tree": page, "version": 1},
                {"tutorial_id": ids[-1], "page_tree": {"layout": []}, "version": 2},
            ]
        )
    for params in ({}, {"force": "true"}):
        r = await trash_it(api, doc["_id"], author, **params)
        assert r.status_code == 409
        detail = r.json()
        assert detail["type"].endswith("/file-in-use")
        assert {t["title"] for t in detail["tutorials"]} == {
            "Mine",
            "Theirs, published",
        }
        assert detail["places"] == ["another author's tutorial"]
        assert "secret" not in r.text
    assert (await db.assets.find_one({"_id": doc["_id"]}))["deleted_at"] is None

    editor = tokens.user("editor")
    r = await trash_it(api, doc["_id"], editor)
    assert (r.status_code, len(r.json()["tutorials"])) == (409, 3)
    assert (await trash_it(api, doc["_id"], editor, force="true")).status_code == 204


@pytest.mark.parametrize(
    ("collection", "record", "place"),
    [
        (
            "tutorials",
            {"title": "T", "status": "published", "cover_image": "{id}"},
            None,
        ),
        ("series", {"cover_image": "/media/{id}"}, "a series"),
        ("series_versions", {"content": {"cover": "{id}"}}, "a series"),
        ("tracks", {"image": "{id}"}, "a track"),
        ("shop_products", {"is_active": True, "image_ids": ["{id}"]}, "a shop product"),
        (
            "platform_settings",
            {"banners": [{"media_url": "/media/{id}"}]},
            "the site's settings",
        ),
    ],
)
async def test_every_place_that_can_use_a_file_counts(
    api, db, stored, tokens, collection, record, place
):
    author = tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    record = json.loads(json.dumps(record).replace("{id}", doc["_id"]))
    await db[collection].insert_one(record)
    r = await trash_it(api, doc["_id"], author)
    assert r.status_code == 409
    detail = r.json()
    assert detail["places"] == ([place] if place else [])
    assert [t["title"] for t in detail["tutorials"]] == ([] if place else ["T"])
    # Gone from there: it can go too.
    await db[collection].delete_one({"_id": record["_id"]})
    assert (await trash_it(api, doc["_id"], author)).status_code == 204


async def test_a_deleted_product_does_not_hold_a_file(api, db, stored, tokens):
    author = tokens.user("author")
    doc = await add_asset(db, stored.assets, author.id)
    await db.shop_products.insert_one({"is_active": False, "image_ids": [doc["_id"]]})
    assert (await trash_it(api, doc["_id"], author)).status_code == 204


async def test_deleting_is_limited_to_60_files_a_minute(api, tokens):
    author = tokens.user("author")
    for number in range(60):
        assert (await trash_it(api, f"no-{number}", author)).status_code == 404
    r = await trash_it(api, "no-61", author)
    assert (r.status_code, r.headers["Retry-After"]) == (429, "60")
