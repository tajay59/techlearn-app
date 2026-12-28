"""The catalogue's routes: what readers see, who may change it, and that a change
shows at once although the lists and counts are cached."""

import pytest
from bson import ObjectId

from techlearn_common.testing import any_redis

pytestmark = pytest.mark.asyncio

SHOP = "/api/v1/shop"
PRODUCTS = f"{SHOP}/products"
NOT_ADMINS = ("editor", "author", "viewer", "student")
NEW = {"sku": "TL-NEW-1", "category": "tools", "name": "Oscilloscope", "price": 99.5}


@pytest.fixture
def admin(tokens):
    return tokens.user("admin")


async def listed(api, **params) -> list[str]:
    r = await api.get(PRODUCTS, params=params)
    assert r.status_code == 200, r.text
    return [item["sku"] for item in r.json()["data"]]


async def seen(api) -> dict:
    """What readers are shown; asking also fills all three caches."""
    page = (await api.get(PRODUCTS, params={"per_page": 100})).json()
    return {
        "prices": {item["sku"]: item["price"] for item in page["data"]},
        "categories": (await api.get(f"{SHOP}/categories")).json(),
        "stock": (await api.get(f"{SHOP}/warehouse")).json(),
    }


async def product(db, sku: str = "TL-MCU-001") -> dict:
    return await db.shop_products.find_one({"sku": sku})


# ---------------------------------------------------------------- readers


async def test_anyone_browses_the_catalogue_a_page_at_a_time(api):
    first = (await api.get(PRODUCTS, params={"per_page": 15})).json()
    assert (first["meta"]["total"], first["meta"]["pages"], len(first["data"])) == (
        20,
        2,
        15,
    )
    second = (await api.get(PRODUCTS, params={"per_page": 15, "page": 2})).json()
    skus = [i["sku"] for i in first["data"] + second["data"]]
    assert len(set(skus)) == 20
    again = (await api.get(PRODUCTS, params={"per_page": 15})).json()
    assert again == first  # from the cache


async def test_filters_search_and_sorting(api):
    assert await listed(api, category="tools") == [
        "TL-TLS-401",
        "TL-TLS-402",
        "TL-TLS-403",
    ]
    assert len(await listed(api, category="all")) == 20
    assert await listed(api, stock="backorder") == ["TL-SEN-103"]
    assert "TL-SEN-103" not in await listed(api, in_stock_only=True)
    assert len(await listed(api, in_stock_only=True)) == 19
    assert await listed(api, has_bundle=True) == ["TL-PCB-202"]
    assert await listed(api, category="tools", used_in_tutorial=True) == ["TL-TLS-402"]
    assert await listed(api, q="saleae") == ["TL-TLS-402"]
    assert await listed(api, q="no such thing") == []
    assert (await listed(api, sort="price_desc"))[0] == "TL-TLS-401"
    assert (await listed(api, sort="price_asc"))[0] == "TL-SEN-103"
    assert (await listed(api, sort="name"))[0] == "TL-ACC-302"  # "5V 2.5A …"
    assert await listed(api, sort="unknown") == await listed(api)


async def test_the_counts_leave_out_removed_products(api, db):
    await db.shop_products.update_one(
        {"sku": "TL-MCU-001"}, {"$set": {"is_active": False}}
    )
    shown = await seen(api)
    assert shown["categories"] == {
        "all": 19,
        "mcu": 3,
        "sensors": 6,
        "pcbs": 4,
        "cables": 3,
        "tools": 3,
    }
    stock = shown["stock"]
    assert [stock[k] for k in ("skus", "in_stock", "low", "backorder")] == [
        19,
        16,
        2,
        1,
    ]
    assert stock["categories"] == 5
    gone = await product(db)
    assert (await api.get(f"{PRODUCTS}/{gone['_id']}")).status_code == 404


async def test_one_product_is_read_by_its_id(api, db):
    doc = await product(db)
    r = await api.get(f"{PRODUCTS}/{doc['_id']}")
    assert (r.status_code, r.json()["sku"]) == (200, "TL-MCU-001")
    assert (await api.get(f"{PRODUCTS}/{ObjectId()}")).status_code == 404
    assert (await api.get(f"{PRODUCTS}/nonsense")).status_code == 404


async def test_a_damaged_cache_entry_is_read_again_from_the_database(api):
    fresh = await seen(api)
    async with any_redis() as redis:
        keys = await redis.keys("shop:*")
        assert len(keys) == 3
        for key in keys:
            await redis.set(key, "{")
    assert await seen(api) == fresh


# ---------------------------------------------------------------- admins


async def test_only_an_admin_changes_the_catalogue(api, db, tokens):
    url = f"{PRODUCTS}/{(await product(db))['_id']}"
    before = await db.shop_products.find().sort("_id").to_list()
    for method, address, body in (
        ("POST", PRODUCTS, NEW),
        ("PUT", url, {"price": 0}),
        ("DELETE", url, None),
    ):
        r = await api.request(method, address, json=body)
        assert r.status_code == 401, method
        for role in NOT_ADMINS:
            headers = tokens.user(role).headers
            r = await api.request(method, address, json=body, headers=headers)
            assert r.status_code == 403, (method, role)
    assert await db.shop_products.find().sort("_id").to_list() == before


async def test_a_product_added_changed_and_removed_shows_at_once(api, admin):
    before = await seen(api)
    body = {**NEW, "tags": [" lab ", ""], "tutorial_paths": ["ohms-law"]}
    r = await api.post(PRODUCTS, json=body, headers=admin.headers)
    assert r.status_code == 201, r.text
    made = r.json()
    assert (made["tags"], made["tutorial_paths"]) == (["lab"], ["ohms-law"])
    shown = await seen(api)
    assert shown["prices"] == {**before["prices"], "TL-NEW-1": 99.5}
    assert shown["categories"]["tools"] == before["categories"]["tools"] + 1
    assert shown["stock"]["in_stock"] == before["stock"]["in_stock"] + 1

    url = f"{PRODUCTS}/{made['id']}"
    change = {"price": 80, "stock": "backorder", "tags": ["scope", " "]}
    r = await api.put(url, json=change, headers=admin.headers)
    assert r.status_code == 200, r.text
    changed = r.json()
    dates = {"created_at", "updated_at"}
    assert {k: v for k, v in changed.items() if k not in dates} == {
        **{k: v for k, v in made.items() if k not in dates},
        **change,
        "tags": ["scope"],
    }
    assert changed["updated_at"] > changed["created_at"]
    shown = await seen(api)
    assert shown["prices"]["TL-NEW-1"] == 80
    assert shown["stock"]["backorder"] == before["stock"]["backorder"] + 1

    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    assert await seen(api) == before
    assert (await api.get(url)).status_code == 404
    for again in (
        await api.delete(url, headers=admin.headers),
        await api.put(url, json={"price": 1}, headers=admin.headers),
    ):
        assert again.status_code == 404


async def test_a_part_number_is_used_once(api, db, admin):
    r = await api.post(
        PRODUCTS, json={**NEW, "sku": "TL-MCU-001"}, headers=admin.headers
    )
    assert (r.status_code, r.json()["detail"]) == (
        409,
        "SKU 'TL-MCU-001' already exists",
    )
    other = await product(db, "TL-MCU-002")
    r = await api.put(
        f"{PRODUCTS}/{other['_id']}", json={"sku": "TL-MCU-001"}, headers=admin.headers
    )
    assert r.status_code == 409
    assert (await product(db, "TL-MCU-002")) == other


@pytest.mark.parametrize(
    "wrong",
    [
        {"name": ""},
        {"price": -1},
        {"price": 100_001},
        {"sku": "a b"},
        {"category": "toys"},
        {"stock": "sold"},
        {"stock_count": -1},
        {"badge": "cheap"},
    ],
)
async def test_wrong_details_are_refused_when_added_and_when_changed(
    api, db, admin, wrong
):
    r = await api.post(PRODUCTS, json={**NEW, **wrong}, headers=admin.headers)
    assert r.status_code == 422
    doc = await product(db)
    r = await api.put(f"{PRODUCTS}/{doc['_id']}", json=wrong, headers=admin.headers)
    assert r.status_code == 422
    assert await product(db) == doc
    assert await db.shop_products.count_documents({}) == 20


async def test_a_change_of_nothing_is_refused(api, db, admin):
    url = f"{PRODUCTS}/{(await product(db))['_id']}"
    assert (await api.put(url, json={}, headers=admin.headers)).status_code == 400


async def test_only_optional_details_can_be_emptied(api, db, admin):
    url = f"{PRODUCTS}/{(await product(db))['_id']}"
    for field in (
        "sku",
        "category",
        "name",
        "description",
        "tags",
        "price",
        "stock",
        "tutorial_paths",
        "image_ids",
    ):
        r = await api.put(url, json={field: None}, headers=admin.headers)
        assert r.status_code == 422, field
    empty = {"stock_count": None, "badge": None, "bundle_savings": None}
    r = await api.put(url, json=empty, headers=admin.headers)
    assert r.status_code == 200
    assert empty.items() <= r.json().items()
    assert len(await listed(api)) == 20


async def test_a_deleted_products_number_can_be_used_again(api, db, tokens):
    admin = tokens.user("admin")
    old = await product(db)
    url = f"{PRODUCTS}/{old['_id']}"
    taken = await api.post(
        PRODUCTS, json={**NEW, "sku": old["sku"]}, headers=admin.headers
    )
    assert taken.status_code == 409  # while the shop still has it
    assert (await api.delete(url, headers=admin.headers)).status_code == 204
    for status in (201, 409):  # once
        r = await api.post(
            PRODUCTS, json={**NEW, "sku": old["sku"]}, headers=admin.headers
        )
        assert r.status_code == status
    kept = await db.shop_products.find({"sku": old["sku"]}).to_list()
    assert sorted(d["is_active"] for d in kept) == [False, True]


async def test_an_id_that_isnt_well_formed_names_no_product(api, admin):
    bad = f"{PRODUCTS}/not-an-id"
    answers = [
        await api.get(bad),
        await api.put(bad, json={"name": "Board"}, headers=admin.headers),
        await api.delete(bad, headers=admin.headers),
    ]
    assert [(r.status_code, r.json()["detail"]) for r in answers] == [
        (404, "Product not found")
    ] * 3


async def test_changes_to_products_are_recorded(api, db, tokens):
    """The audit log (Data Schema 5.18): what changed, by name, and who did it."""
    admin = tokens.user("admin")
    created = (await api.post(PRODUCTS, json=NEW, headers=admin.headers)).json()
    url = f"{PRODUCTS}/{created['id']}"
    for change in (NEW, NEW | {"name": "Scope", "price": 80}):  # the first is no change
        assert (await api.put(url, json=change, headers=admin.headers)).is_success
    for _ in range(2):  # the second time it is gone
        await api.delete(url, headers=admin.headers)
    await api.post(PRODUCTS, json=NEW, headers=tokens.user("editor").headers)

    entries = await db.audit_log.find().sort("_id").to_list()
    assert [(e["action"], e["details"]) for e in entries] == [
        ("product.create", {"name": "Oscilloscope"}),
        ("product.update", {"name": "Scope", "changed_fields": ["name", "price"]}),
        ("product.delete", {"name": "Scope"}),
    ]
    assert {(e["actor_id"], e["target_id"]) for e in entries} == {
        (ObjectId(admin.id), created["id"])
    }
