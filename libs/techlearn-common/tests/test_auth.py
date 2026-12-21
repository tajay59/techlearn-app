"""The access-token check every service uses (TAD RISK-8, RISK-19).

These tests pin the behaviour the nine copied `utils/auth.py` files had, so the
shared package behaves exactly as they did. With TL_AUTH_IMPL=legacy (run from
a service's folder) they run against that service's old copy instead.
"""
import os
import time

import jwt
import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

KEY = "auth-tests-secret-not-for-production-0123456789"
OTHER_KEY = "another-secret-not-for-production-0123456789ab"


@pytest.fixture(scope="module")
def impl():
    """(decode_access_token, get_current_user) of the implementation under test."""
    if os.environ.get("TL_AUTH_IMPL") == "legacy":
        os.environ["SECRET_KEY"] = KEY
        from utils import auth  # the service's own copy, from its folder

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
def client(impl):
    _, current_user = impl
    app = FastAPI()

    @app.get("/me")
    def me(user: tuple = Depends(current_user)):
        return {"user_id": user[0], "role": user[1]}

    return TestClient(app)


def test_bearer_header_gives_user_and_role(client):
    r = client.get("/me", headers={"Authorization": f"Bearer {token(role='admin')}"})
    assert r.status_code == 200 and r.json() == {"user_id": "user-1", "role": "admin"}


@pytest.mark.parametrize("header", [None, "", "Basic abc", "bearer " + "x", "Token abc"])
def test_missing_or_other_scheme_answers_missing_token(client, header):
    headers = {} if header is None else {"Authorization": header}
    r = client.get("/me", headers=headers)
    assert r.status_code == 401 and r.json() == {"detail": "Missing token"}


def test_bearer_with_bad_token_answers_invalid_token(client):
    r = client.get("/me", headers={"Authorization": f"Bearer {token(type='refresh')}"})
    assert r.status_code == 401 and r.json() == {"detail": "Invalid token"}


def test_dependency_reads_only_the_authorization_header(client):
    # The OpenAPI document of every service shows this one header parameter;
    # the shared dependency must keep it, or the drift check fails.
    schema = client.app.openapi()
    params = schema["paths"]["/me"]["get"]["parameters"]
    assert [(p["name"], p["in"], p.get("required", False)) for p in params] == [
        ("authorization", "header", False)]


# ── Only in the shared package ────────────────────────────────────────────────

shared_only = pytest.mark.skipif(os.environ.get("TL_AUTH_IMPL") == "legacy",
                                 reason="not in the old copies")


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
