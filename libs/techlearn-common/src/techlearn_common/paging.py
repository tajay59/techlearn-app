# pyright: strict
"""One paging style for every list (docs/api/README.md, section 4.5; decision A-6).

    @router.get("", response_model=Page[UserResponse])
    async def list_users(paging: Paging = Depends(), ...):
        users, total = await paging.find(db.users, {}, [("_id", -1)])
        return paging.answer([_serialize(u) for u in users], total)

The request takes `page` and `per_page`; the answer is
`{data: [...], meta: {total, page, per_page, pages}}`.
"""

import math
from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import Query
from pydantic import BaseModel
from pymongo.asynchronous.collection import AsyncCollection

from techlearn_common.mongo import Document

DEFAULT_PER_PAGE = 20
MAX_PER_PAGE = 100
MAX_PAGE = 1_000_000  # MongoDB refuses to skip more than a 64-bit number of records


class PageMeta(BaseModel):
    total: int
    page: int
    per_page: int
    pages: int


class Page[Item](BaseModel):
    data: list[Item]
    meta: PageMeta


class Paging:
    """The page a request asks for; a route takes it with `Depends()`."""

    def __init__(
        self,
        page: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 1,
        per_page: Annotated[int, Query(ge=1, le=MAX_PER_PAGE)] = DEFAULT_PER_PAGE,
    ):
        self.page = page
        self.per_page = per_page

    @property
    def skip(self) -> int:
        return (self.page - 1) * self.per_page

    async def find(
        self,
        collection: AsyncCollection[Document],
        query: Document,
        sort: Sequence[tuple[str, int]],
        projection: Document | None = None,
    ) -> tuple[list[Document], int]:
        """This page of the matches, and how many there are on all pages.

        End `sort` with `_id` unless a field in it is unique: records alike in the
        others have no order, and a page can then repeat one and leave out another."""
        total = await collection.count_documents(query)
        if self.skip >= total:
            return [], total
        cursor = collection.find(query, projection).sort(list(sort))
        docs = await cursor.skip(self.skip).limit(self.per_page).to_list()
        return docs, total

    def meta(self, total: int) -> dict[str, int]:
        return {
            "total": total,
            "page": self.page,
            "per_page": self.per_page,
            "pages": max(1, math.ceil(total / self.per_page)),
        }

    def answer(self, data: Sequence[Any], total: int) -> dict[str, Any]:
        return {"data": list(data), "meta": self.meta(total)}
