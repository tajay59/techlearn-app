"""The access-token check every service uses (TAD RISK-8, RISK-19).

These tests pinned the behaviour of the copied `utils/auth.py` files before the
shared package replaced them, and passed against both. With TL_IMPL=service,
run from a service's folder, they test that service's `utils/auth.py`, which
configures the package with the service's key; a service without one skips
them (CI runs them from every service's folder, in a run of its own so the key
is set before `config` loads).
"""
import os
import time
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI, HTTPException

if os.environ.get("TL_IMPL") == "service":
    jwt = pytest.importorskip("jwt")  # a service without the auth extra skips these
else:
    import jwt  # in the package: uv sync --all-extras

KEY = "auth-tests-secret-not-for-production-0123456789"
OTHER_KEY = "another-secret-not-for-production-0123456789ab"


@pytest.fixture(scope="module")
def impl():
    """(decode_access_token, get_current_user) of the implementation under test."""
    if os.environ.get("TL_IMPL") == "service":
        if not Path("utils/auth.py").is_file():
            pytest.skip("this service doesn't check tokens")
        os.environ["SECRET_KEY"] = KEY
        from utils import auth  # the service's own module, from its folder

        return auth.decode_access_token, auth.get_current_user
    from techlearn_common.auth import AccessTokenVerifier

    verifier = AccessTokenVerifier(KEY)
    return verifier.decode, verifier.current_user


def token(key=KEY, alg="HS256", **overrides):
    claims = {"sub": "user-1", "role": "author", "type": "access", "iss": "techlearn-jwt",
              "exp": int(time.time()) + 600}
    claims.update(overrides)
    for k in [k for k, v in claims.items() if v is None]:
        del claims[k]
    return jwt.encode(claims, key, algorithm=alg)


def detail_of(fn, *args):
    with pytest.raises(HTTPException) as e:
        fn(*args)
    return e.value.status_code, e.value.detail


def test_valid_access_token_returns_its_claims(impl):
    decode, _ = impl
    claims = decode(token())
    assert claims["sub"] == "user-1" and claims["role"] == "author" and claims["type"] == "access"


@pytest.mark.parametrize("bad", [
    pytest.param(dict(exp=int(time.time()) - 5), id="expired"),
    pytest.param(dict(key=OTHER_KEY), id="other-key"),
    pytest.param(dict(exp=None), id="no-exp"),
    pytest.param(dict(sub=None), id="no-sub"),
    pytest.param(dict(type="refresh"), id="refresh-token"),
    pytest.param(dict(type=None), id="no-type"),
    pytest.param(dict(role=None), id="no-role"),
    pytest.param(dict(role=""), id="empty-role"),
    pytest.param(dict(alg="HS512"), id="other-algorithm"),
])
def test_rejected_tokens_answer_401_invalid_token(impl, bad):
    decode, _ = impl
    assert detail_of(decode, token(**bad)) == (401, "Invalid token")


def test_unsigned_token_is_rejected(impl):
    decode, _ = impl
    unsigned = jwt.encode({"sub": "u", "role": "admin", "type": "access",
                           "exp": int(time.time()) + 600}, None, algorithm="none")
    assert detail_of(decode, unsigned) == (401, "Invalid token")


@pytest.mark.parametrize("garbage", ["", "x", "a.b.c", "Bearer"])
def test_garbage_is_rejected(impl, garbage):
    decode, _ = impl
    assert detail_of(decode, garbage) == (401, "Invalid token")


@pytest.fixture(scope="module")
def current_user(impl):
    return impl[1]


def test_bearer_header_gives_user_and_role(current_user):
    assert current_user(authorization=f"Bearer {token(role='admin')}") == ("user-1", "admin")


@pytest.mark.parametrize("header", [None, "", "Basic abc", "bearer " + "x", "Token abc"])
def test_missing_or_other_scheme_answers_missing_token(current_user, header):
    assert detail_of(current_user, header) == (401, "Missing token")


def test_bearer_with_bad_token_answers_invalid_token(current_user):
    assert detail_of(current_user, f"Bearer {token(type='refresh')}") == (401, "Invalid token")


def test_dependency_reads_only_the_authorization_header(current_user):
    # The OpenAPI document of every service shows this one header parameter;
    # the shared dependency must keep it, or the drift check fails.
    app = FastAPI()

    @app.get("/me")
    def me(user: tuple = Depends(current_user)):
        return {"user_id": user[0], "role": user[1]}

    params = app.openapi()["paths"]["/me"]["get"]["parameters"]
    assert [(p["name"], p["in"], p.get("required", False)) for p in params] == [
        ("authorization", "header", False)]


# ── Only in the shared package ────────────────────────────────────────────────

shared_only = pytest.mark.skipif(os.environ.get("TL_IMPL") == "service",
                                 reason="tests the package itself")


@shared_only
@pytest.mark.parametrize("key, algorithms", [("", ("HS256",)), (KEY, ()), (KEY, ("none",)),
                                             (KEY, ("HS256", "None"))])
def test_verifier_refuses_an_empty_key_or_no_real_algorithm(key, algorithms):
    from techlearn_common.auth import AccessTokenVerifier

    with pytest.raises(ValueError):
        AccessTokenVerifier(key, algorithms)


@shared_only
def test_require_admin():
    from techlearn_common.auth import require_admin

    require_admin("admin")
    for role in ("editor", "author", "learner", "", None):
        assert detail_of(require_admin, role) == (403, "Admin only")
