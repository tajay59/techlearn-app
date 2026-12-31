"""The colour of the e-mails' buttons comes from the Theme page, with a real
MongoDB (Design Brief 11.4)."""

import pytest
from pymongo.errors import ServerSelectionTimeoutError

pytestmark = pytest.mark.asyncio

DEFAULT = "#133250"


@pytest.mark.parametrize(
    ("stored", "used"),
    [
        (None, DEFAULT),
        ({}, DEFAULT),
        ({"theme": None}, DEFAULT),
        ({"theme": {"brand_primary": "#0b5cab"}}, "#0b5cab"),
        ({"theme": {"brand_primary": '#fff" onload="x'}}, DEFAULT),
    ],
)
async def test_the_brand_colour_is_read_when_sending(db, monkeypatch, stored, used):
    import template

    monkeypatch.setattr(template, "get_db", lambda: db)
    await db.platform_settings.delete_many({})
    if stored is not None:
        await db.platform_settings.insert_one(dict(stored))
    assert await template.brand_colour() == used


async def test_an_email_goes_out_without_the_settings(monkeypatch):
    import template

    class Down:
        async def find_one(self, *_args):
            raise ServerSelectionTimeoutError("no server")

    class Db:
        platform_settings = Down()

    monkeypatch.setattr(template, "get_db", Db)
    assert await template.brand_colour() == DEFAULT
