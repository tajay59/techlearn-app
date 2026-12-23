"""An ID that isn't well formed names nothing: 404, never a server error
(docs/api/README.md, section 4.3)."""

import pytest

pytestmark = pytest.mark.asyncio

PROGRESS = "/api/v1/progress/not-an-id"
TRACK = "/api/v1/tracks/not-an-id"


@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("GET", PROGRESS, None),
        ("PUT", PROGRESS, {"read_percentage": 10}),
        (
            "POST",
            f"{PROGRESS}/quiz",
            {"quiz_block_id": "q1", "score": 1, "max_score": 2, "passed": False},
        ),
        ("GET", f"{PROGRESS}/flashcards/b1/progress", None),
        ("POST", f"{PROGRESS}/flashcards/b1/progress", {"card_id": "c1"}),
        ("GET", f"{PROGRESS}/procedure/b1/progress", None),
        ("POST", f"{PROGRESS}/procedure/b1/progress", {"step_id": "s1"}),
        ("PUT", TRACK, {"name": "Radio"}),
        ("DELETE", TRACK, None),
    ],
)
async def test_a_malformed_id_is_not_found(api, db, tokens, method, url, body):
    admin = tokens.user("admin")
    r = await api.request(method, url, json=body, headers=admin.headers)
    assert r.status_code == 404, r.text
    assert await db.progress.count_documents({}) == 0
