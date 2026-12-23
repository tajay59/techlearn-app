"""What a start writes to the database (Data Schema 5.15 and 13.6), with a real
MongoDB.

Every uvicorn worker makes the indexes and seeds at start-up, so they race: here
many at the same moment, and one overtaking another at every step (`overtake`)."""

import asyncio

import pytest
import pytest_asyncio
from pymongo.errors import BulkWriteError, DuplicateKeyError, OperationFailure

from services.seeder import SEED_PRODUCTS, ensure_indexes, seed_products

pytestmark = pytest.mark.asyncio

SKUS = sorted(p["sku"] for p in SEED_PRODUCTS)
INDEXES = {
    "_id_",
    "sku_active",
    "badge_1",
    "is_active_1",
    "category_1_stock_1_sku_1",
    "category_1_stock_1_price_1",
    "category_1_stock_1_name_1",
    "products_text_search",
}
OLD_TEXT_INDEX = "name_text_description_text_tags_text"
OLD_TEXT_KEYS = [("name", "text"), ("description", "text"), ("tags", "text")]


async def start() -> None:
    """What main.py runs in each worker, in its order."""
    await ensure_indexes()
    await seed_products()


@pytest_asyncio.fixture
async def empty(db):
    """The database of a first start: `api` has started the service, so what
    that wrote is dropped."""
    await db.client.drop_database(db.name)
    return db


async def products(db) -> list[dict]:
    return await db.shop_products.find().sort("sku").to_list()


async def indexes(db) -> set[str]:
    return set(await db.shop_products.index_information())


async def assert_one_copy(db) -> None:
    assert [d["sku"] for d in await products(db)] == SKUS
    assert await indexes(db) == INDEXES


# ---------------------------------------------------------------- the first start


async def test_the_first_start_leaves_one_copy_of_everything(db):
    await assert_one_copy(db)
    assert len(set(SKUS)) == len(SEED_PRODUCTS) == 20
    assert (await db.shop_products.index_information())["sku_active"]["unique"] is True
    fields = {"tags", "tutorial_paths", "stock_count", "badge", "bundle_savings"}
    for doc in await products(db):  # what the seed leaves out is filled in
        assert fields <= doc.keys()
        assert doc["is_active"] is True
        assert doc["created_at"] == doc["updated_at"]


# ---------------------------------------------------------------- workers racing


async def test_many_workers_at_the_same_moment_leave_one_copy_and_no_error(empty):
    for _ in range(10):
        await asyncio.gather(*(start() for _ in range(8)))
        await assert_one_copy(empty)
        await empty.client.drop_database(empty.name)


async def test_a_worker_overtaken_at_any_step_leaves_one_copy(empty, overtake):
    at = 0
    while await overtake(start, start, at):
        await assert_one_copy(empty)
        await empty.client.drop_database(empty.name)
        at += 1
    assert at == 11  # six indexes, two drops, text index, count, insert


async def with_the_old_text_index(db) -> None:
    await db.client.drop_database(db.name)
    await db.shop_products.insert_one({"sku": "OLD-1", "name": "Old", "badge": None})
    await db.shop_products.create_index(OLD_TEXT_KEYS)
    assert OLD_TEXT_INDEX in await indexes(db)


async def test_workers_racing_to_replace_the_old_text_index_agree(empty, overtake):
    at = 0
    while True:
        await with_the_old_text_index(empty)
        if not await overtake(start, start, at):
            break
        assert await indexes(empty) == INDEXES
        at += 1
    assert at >= 10
    for _ in range(5):
        await with_the_old_text_index(empty)
        await asyncio.gather(*(start() for _ in range(8)))
        assert await indexes(empty) == INDEXES


async def test_an_older_database_that_reports_the_missing_text_index_is_no_error(
    empty, monkeypatch
):
    """MongoDB 9 says nothing when there is no old index to drop; 7 did."""
    from pymongo.asynchronous.collection import AsyncCollection

    async def not_found(self, name):
        raise OperationFailure("index not found", 27)

    monkeypatch.setattr(AsyncCollection, "drop_index", not_found)
    await start()
    await assert_one_copy(empty)


# ---------------------------------------------------------------- later starts


async def test_a_second_start_changes_nothing(db):
    before = await products(db), await indexes(db)
    await start()
    assert (await products(db), await indexes(db)) == before


async def test_what_an_admin_changed_or_removed_stays_so(api, db, tokens):
    admin = tokens.user("admin").headers
    first, second, *_ = await products(db)
    url = "/api/v1/shop/products"
    r = await api.delete(f"{url}/{first['_id']}", headers=admin)
    assert r.status_code == 204
    change = {"sku": "NEW-SKU", "price": 1.5}
    r = await api.put(f"{url}/{second['_id']}", json=change, headers=admin)
    assert r.status_code == 200
    before = await products(db)
    await start()
    assert await products(db) == before


async def test_a_shop_with_every_product_removed_stays_empty(api, db, tokens):
    """Removing a product hides it, so the collection still isn't empty."""
    admin = tokens.user("admin").headers
    for doc in await products(db):
        r = await api.delete(f"/api/v1/shop/products/{doc['_id']}", headers=admin)
        assert r.status_code == 204
    await start()
    assert (await api.get("/api/v1/shop/products")).json()["meta"]["total"] == 0


# ---------------------------------------------------------------- a start that stopped half-way


async def test_a_start_that_stopped_among_the_indexes_is_finished(empty):
    await empty.shop_products.create_index("sku", unique=True)
    await empty.shop_products.create_index("badge")
    await start()
    await assert_one_copy(empty)


async def test_products_seeded_in_part_are_left_as_they_are(empty):
    """Nothing is added to a collection that holds any product (Data Schema 13.6)."""
    await empty.shop_products.insert_one(dict(SEED_PRODUCTS[0]))
    await start()
    assert len(await products(empty)) == 1


# ---------------------------------------------------------------- data in the way


async def test_a_product_added_meanwhile_is_kept_and_the_rest_seeded(empty, overtake):
    sku = SKUS[0]

    async def one_product():
        await empty.shop_products.insert_one(
            {"sku": sku, "name": "Mine", "is_active": True}
        )

    assert await overtake(start, one_product, 10)  # counted none, then this
    assert [d["sku"] for d in await products(empty)] == SKUS
    assert (await empty.shop_products.find_one({"sku": sku}))["name"] == "Mine"


async def test_the_older_index_on_part_numbers_is_replaced(empty):
    """It also counted deleted products."""
    await empty.shop_products.create_index("sku", unique=True)
    await empty.shop_products.insert_one(
        {"sku": "TL-1", "name": "Deleted", "is_active": False}
    )
    await start()
    assert await indexes(empty) == INDEXES
    new = {"sku": "TL-1", "name": "New", "is_active": True}
    await empty.shop_products.insert_one(new)
    with pytest.raises(DuplicateKeyError):
        await empty.shop_products.insert_one({**new, "_id": "another"})


async def test_a_part_number_stored_twice_stops_the_start_and_loses_nothing(empty):
    """Which copy to keep is for a person to say."""
    twice = [
        {"sku": "TL-1", "name": name, "is_active": True} for name in ("One", "Two")
    ]
    await empty.shop_products.insert_many(twice)
    with pytest.raises(DuplicateKeyError):
        await start()
    assert sorted(d["name"] for d in await products(empty)) == ["One", "Two"]

    await empty.shop_products.delete_one({"name": "Two"})
    await start()
    assert await indexes(empty) == INDEXES
    assert [d["name"] for d in await products(empty)] == ["One"]


async def test_an_error_other_than_a_duplicate_stops_the_start(empty, overtake):
    await empty.create_collection("shop_products", validator={"price": {"$ne": 89.0}})
    taken = next(p for p in SEED_PRODUCTS if p["price"] != 89.0)

    async def one_product():
        await empty.shop_products.insert_one({**taken, "is_active": True})

    with pytest.raises(BulkWriteError) as failed:
        await overtake(start, one_product, 10)
    codes = {e["code"] for e in failed.value.details["writeErrors"]}
    assert codes == {11000, 121}  # a duplicate, and refused by the validator


async def test_a_write_the_database_did_not_confirm_stops_the_start(empty, monkeypatch):
    from pymongo.asynchronous.collection import AsyncCollection

    async def unconfirmed(self, docs, ordered=True):
        raise BulkWriteError({"writeErrors": [], "writeConcernErrors": [{"code": 64}]})

    monkeypatch.setattr(AsyncCollection, "insert_many", unconfirmed)
    with pytest.raises(BulkWriteError):
        await start()
