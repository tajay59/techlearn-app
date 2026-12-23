# pyright: strict
"""Times in JSON: RFC 3339, in UTC, with the offset (docs/api/README.md,
section 4.4). FastAPI writes them so in an answer; this is for JSON that a
service writes itself, such as a cached answer or an event."""

from datetime import UTC, datetime
from typing import Any


def rfc3339(value: datetime) -> str:
    """For example `2026-12-16T14:02:11Z`. A time without an offset is in UTC."""
    aware = value if value.tzinfo else value.replace(tzinfo=UTC)
    return aware.astimezone(UTC).isoformat().replace("+00:00", "Z")


def json_default(value: Any) -> str:
    """For `json.dumps(..., default=json_default)`: times as above, and other
    things JSON doesn't have, such as an ObjectId, as text."""
    return rfc3339(value) if isinstance(value, datetime) else str(value)
