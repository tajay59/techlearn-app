"""What the user API tells about a second factor: that there is one, and
nothing else of it (ADR-0031, TC-ACC-34)."""

from bson import ObjectId

from routers.users import _serialize


def _user(**extra) -> dict:
    return {
        "_id": ObjectId(),
        "username": "ada",
        "email": "ada@example.com",
        "role": "admin",
        "hashed_password": "hash",
        **extra,
    }


def test_only_whether_there_is_one_leaves_the_service():
    answer = _serialize(
        _user(
            mfa={
                "totp_secret_enc": "gAAAA-secret",
                "last_step": 5,
                "recovery_codes": [{"hash": "$argon2id$x", "used_at": None}],
            }
        )
    )
    assert answer["second_factor"] is True
    assert (
        "mfa" not in answer
        and "gAAAA" not in str(answer)
        and "argon2" not in str(answer)
    )


def test_an_account_without_one():
    assert _serialize(_user())["second_factor"] is False
    assert _serialize(_user(mfa=None))["second_factor"] is False
