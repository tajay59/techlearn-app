"""Who uploaded or deleted a file is text now, and an ObjectId from a later
release on (Data Schema 3.2): the service must read both alike. And a file's
address is worked out, never stored, so it follows the CDN's (DATA-16)."""

import pytest
from bson import ObjectId
from samples import ASSETS, picture

from config import settings

pytestmark = pytest.mark.asyncio
# Not named "stored": that is the fixture that keeps tests out of the real folders.
FORMS = pytest.mark.parametrize("as_stored", [str, ObjectId])


async def upload(api, user) -> str:
    files = {"file": ("a.png", picture(), "image/png")}
    r = await api.post(ASSETS, files=files, headers=user.headers)
    assert r.status_code == 202, r.text
    return r.json()["asset_id"]


@FORMS
async def test_an_uploader_keeps_their_file(api, db, tokens, as_stored):
    ann, ben, admin = (tokens.user(r) for r in ("author", "author", "admin"))
    asset = await upload(api, ann)
    await db.assets.update_one({}, {"$set": {"uploaded_by": as_stored(ann.id)}})
    url = f"{ASSETS}/{asset}"

    [mine] = (await api.get(ASSETS, headers=ann.headers)).json()["data"]
    assert (mine["id"], mine["uploaded_by"]) == (asset, ann.id)
    assert (await api.get(ASSETS, headers=ben.headers)).json()["data"] == []
    for user, status in ((ann, 200), (ben, 403)):
        r = await api.patch(url, json={"alt_text": "A"}, headers=user.headers)
        assert r.status_code == status
    one = (await api.get(url, headers=ann.headers)).json()
    assert one["uploaded_by"] == ann.id

    assert (await api.delete(url, headers=ann.headers)).status_code == 204
    await db.assets.update_one({}, {"$set": {"deleted_by": as_stored(ann.id)}})
    [trashed] = (await api.get(f"{ASSETS}/trash", headers=admin.headers)).json()["data"]
    assert (trashed["uploaded_by"], trashed["deleted_by"]) == (ann.id, ann.id)


async def test_the_address_follows_the_cdn(api, db, tokens, monkeypatch):
    ann = tokens.user("author")
    asset = await upload(api, ann)
    doc = await db.assets.find_one()
    assert not {"public_url", "embed_url"} & set(doc)
    # The previous release stored the address of the day.
    await db.assets.update_one({}, {"$set": {"public_url": "https://old.example/x"}})
    monkeypatch.setattr(settings, "cdn_base_url", "https://cdn.example.com")
    [mine] = (await api.get(ASSETS, headers=ann.headers)).json()["data"]
    one = (await api.get(f"{ASSETS}/{asset}", headers=ann.headers)).json()
    assert mine["public_url"] == one["public_url"] == f"https://cdn.example.com/{asset}"
