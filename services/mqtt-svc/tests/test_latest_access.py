"""GET /api/v1/mqtt/latest is for authors, editors and admins (Security model
SD-2): readers get live values through /ws/mqtt, which limits them to the
topics published tutorials use."""

import asyncio

import pytest
from fastapi import HTTPException

from routers.brokers import get_latest


class Redis:
    async def get(self, key):
        return "21.5" if key == "mqtt:latest:b1:lab/temp" else None


@pytest.mark.parametrize("role", ["student"])
def test_others_are_refused(role):
    with pytest.raises(HTTPException) as e:
        asyncio.run(get_latest("b1", "lab/temp", ("u1", role), Redis()))
    assert e.value.status_code == 403


@pytest.mark.parametrize("role", ["author", "editor", "admin"])
def test_authors_editors_and_admins_read_any_topic(role):
    assert asyncio.run(get_latest("b1", "lab/temp", ("u1", role), Redis())) == {
        "broker_id": "b1",
        "topic": "lab/temp",
        "value": "21.5",
    }
