"""Times in the JSON a service writes itself (techlearn_common.times)."""

import json
from datetime import UTC, datetime, timedelta, timezone

import pytest

from techlearn_common.times import json_default, rfc3339


@pytest.mark.parametrize(
    "value",
    [
        datetime(2026, 12, 16, 14, 2, 11, tzinfo=UTC),
        datetime(2026, 12, 16, 14, 2, 11),
        datetime(2026, 12, 16, 9, 2, 11, tzinfo=timezone(timedelta(hours=-5))),
    ],
)
def test_a_time_is_in_utc_and_says_so(value):
    assert rfc3339(value) == "2026-12-16T14:02:11Z"


def test_json_has_times_with_their_offset_and_other_things_as_text():
    class ID:
        def __str__(self):
            return "675f9a1c2b3e4d5f6a7b8c9d"

    value = {"at": datetime(2026, 12, 16, 14, 2, 11, 482000, tzinfo=UTC), "id": ID()}
    assert json.loads(json.dumps(value, default=json_default)) == {
        "at": "2026-12-16T14:02:11.482000Z",
        "id": "675f9a1c2b3e4d5f6a7b8c9d",
    }
