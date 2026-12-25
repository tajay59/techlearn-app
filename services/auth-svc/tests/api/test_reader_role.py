"""Everyone who reads is a `viewer` (PRD ACC-9), also on an account that still
holds the role `student` from before, with a real MongoDB and Redis."""

import jwt
import pytest

from tests.api.test_email_addresses import AUTH, PASSWORD, account

pytestmark = pytest.mark.asyncio


async def test_an_older_reader_signs_in_as_a_viewer(api, db):
    await account(db, "ann@example.org", role="student")
    form = {"username": "ann@example.org", "password": PASSWORD}
    r = await api.post(f"{AUTH}/login", data=form)
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    claims = jwt.decode(token, options={"verify_signature": False})
    assert claims["role"] == "viewer"
    me = await api.get(f"{AUTH}/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["role"] == "viewer"
