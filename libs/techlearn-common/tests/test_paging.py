"""One paging style for every list (decision A-6). The queries run against a real
MongoDB in the services' API tests."""

import asyncio
from typing import Any, cast

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("pymongo")

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from techlearn_common.paging import MAX_PAGE, Page, Paging


class Item(BaseModel):
    id: int


class Records:
    """A collection of `count` records, that remembers what it was asked."""

    def __init__(self, count: int):
        self.docs = [{"id": i} for i in range(count)]
        self.asked: list[Any] = []

    async def count_documents(self, query: Any) -> int:
        return len(self.docs)

    def find(self, query: Any, projection: Any) -> Records:
        self.asked.append((query, projection))
        return self

    def sort(self, order: Any) -> Records:
        self.asked.append(order)
        return self

    def skip(self, n: int) -> Records:
        self.docs = self.docs[n:]
        return self

    def limit(self, n: int) -> Records:
        self.docs = self.docs[:n]
        return self

    async def to_list(self) -> list[dict[str, int]]:
        return self.docs


def client(count: int) -> TestClient:
    app = FastAPI()

    @app.get("/items", response_model=Page[Item])
    async def items(paging: Paging = Depends()):  # pyright: ignore[reportUnusedFunction]
        docs, total = await paging.find(cast(Any, Records(count)), {}, [("_id", 1)])
        return paging.answer(docs, total)

    return TestClient(app)


def test_pages_together_hold_every_record_once():
    api, seen = client(45), []
    for page in (1, 2, 3):
        body = api.get("/items", params={"page": page}).json()
        assert body["meta"] == {"total": 45, "page": page, "per_page": 20, "pages": 3}
        seen += [item["id"] for item in body["data"]]
    assert seen == list(range(45))


def test_a_page_past_the_end_and_an_empty_list():
    past = client(5).get("/items", params={"page": 9, "per_page": 2}).json()
    assert past == {
        "data": [],
        "meta": {"total": 5, "page": 9, "per_page": 2, "pages": 3},
    }
    empty = client(0).get("/items").json()
    assert empty["meta"] == {"total": 0, "page": 1, "per_page": 20, "pages": 1}


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": MAX_PAGE + 1},
        {"per_page": 0},
        {"per_page": 101},
        {"page": "x"},
    ],
)
def test_limits(params: dict[str, Any]):
    assert client(1).get("/items", params=params).status_code == 422


def test_the_query_the_order_and_the_projection_are_passed_on():
    records = Records(3)
    found = Paging(2, 2).find(
        cast(Any, records), {"a": 1}, [("n", -1), ("_id", -1)], {"big": 0}
    )
    assert asyncio.run(found) == ([{"id": 2}], 3)
    assert records.asked == [({"a": 1}, {"big": 0}), [("n", -1), ("_id", -1)]]
