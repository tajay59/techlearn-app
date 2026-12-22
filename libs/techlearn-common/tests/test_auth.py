"""The access-token check every service uses (TAD RISK-8, RISK-19; ADR-0029).

With TL_IMPL=service, run from a service's folder, these tests check that
service's `utils/auth.py`, which configures the package with the service's
public keys; a service without one skips them (CI runs them from every
service's folder, in a run of its own so the keys are set before `config`
loads).

Tokens are signed with EdDSA (Ed25519) and name their key in `kid`. HS256 is
refused, also when the "secret" is the public key itself (algorithm
confusion), and so is an unknown key ID.
"""

import base64
import hashlib
import hmac
import json
import os
import time
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI, HTTPException

if os.environ.get("TL_IMPL") == "service":
    jwt = pytest.importorskip("jwt")  # a service without the auth extra skips these
    pytest.importorskip("cryptography")
else:
    import jwt  # in the package: uv sync --all-extras

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _public_text(private: Ed25519PrivateKey) -> str:
    return _b64(private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw))


def _kid(private: Ed25519PrivateKey) -> str:
    raw = private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return _b64(hashlib.sha256(raw).digest())[:16]


KEY = Ed25519PrivateKey.generate()  # the signer the verifier trusts
OLD_KEY = Ed25519PrivateKey.generate()  # also trusted: a key change in progress
OTHER_KEY = Ed25519PrivateKey.generate()  # never trusted
PUBLIC_KEYS = f"{_public_text(KEY)},{_public_text(OLD_KEY)}"


@pytest.fixture(scope="module")
def impl():
    """(decode_access_token, get_current_user) of the implementation under test."""
    if os.environ.get("TL_IMPL") == "service":
        if not Path("utils/auth.py").is_file():
            pytest.skip("this service doesn't check tokens")
        os.environ["TOKEN_PUBLIC_KEYS"] = PUBLIC_KEYS
        os.environ.setdefault(
            "MFA_ENCRYPTION_KEY", "MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="
        )
        # Only auth-svc reads this one: it signs the tokens, and always accepts
        # its own key besides TOKEN_PUBLIC_KEYS.
        os.environ["TOKEN_SIGNING_KEY"] = _b64(KEY.private_bytes_raw())
        from utils import auth  # the service's own module, from its folder

        return auth.decode_access_token, auth.get_current_user
    from techlearn_common.auth import AccessTokenVerifier

    verifier = AccessTokenVerifier(PUBLIC_KEYS)
    return verifier.decode, verifier.current_user


def token(key=KEY, kid="auto", **overrides):
    claims = {
        "sub": "user-1",
        "role": "author",
        "type": "access",
        "iss": "techlearn-jwt",
        "sid": "session-1",
        "exp": int(time.time()) + 600,
    }
    claims.update(overrides)
    for k in [k for k, v in claims.items() if v is None]:
        del claims[k]
    headers = {} if kid is None else {"kid": _kid(key) if kid == "auto" else kid}
    return jwt.encode(claims, key, algorithm="EdDSA", headers=headers)


def hs256_token(secret: bytes, kid: str) -> str:
    """Built by hand: PyJWT refuses to use a key-shaped secret for HMAC."""
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT", "kid": kid}).encode())
    body = _b64(
        json.dumps(
            {
                "sub": "user-1",
                "role": "admin",
                "type": "access",
                "exp": int(time.time()) + 600,
            }
        ).encode()
    )
    sig = hmac.new(secret, f"{header}.{body}".encode(), hashlib.sha256).digest()
    return f"{header}.{body}.{_b64(sig)}"


def detail_of(fn, *args):
    with pytest.raises(HTTPException) as e:
        fn(*args)
    return e.value.status_code, e.value.detail


def test_valid_access_token_returns_its_claims(impl):
    decode, _ = impl
    claims = decode(token())
    assert (claims["sub"], claims["role"], claims["type"], claims["sid"]) == (
        "user-1",
        "author",
        "access",
        "session-1",
    )


def test_token_from_the_old_key_still_passes_during_a_key_change(impl):
    decode, _ = impl
    assert decode(token(key=OLD_KEY))["sub"] == "user-1"


@pytest.mark.parametrize(
    "bad",
    [
        pytest.param(dict(exp=int(time.time()) - 5), id="expired"),
        pytest.param(dict(key=OTHER_KEY), id="untrusted-key"),
        pytest.param(
            dict(key=OTHER_KEY, kid=_kid(KEY)), id="untrusted-key-trusted-kid"
        ),
        pytest.param(dict(kid=None), id="no-kid"),
        pytest.param(dict(kid="unknown-key-id"), id="unknown-kid"),
        pytest.param(dict(kid=_kid(OLD_KEY)), id="kid-of-another-trusted-key"),
        pytest.param(dict(exp=None), id="no-exp"),
        pytest.param(dict(sub=None), id="no-sub"),
        pytest.param(dict(type="refresh"), id="refresh-token"),
        pytest.param(dict(type=None), id="no-type"),
        pytest.param(dict(role=None), id="no-role"),
        pytest.param(dict(role=""), id="empty-role"),
    ],
)
def test_rejected_tokens_answer_401_invalid_token(impl, bad):
    decode, _ = impl
    assert detail_of(decode, token(**bad)) == (401, "Invalid token")


@pytest.mark.parametrize(
    "secret",
    [
        pytest.param(_public_text(KEY).encode(), id="public-key-text-as-secret"),
        pytest.param(
            KEY.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw),
            id="raw-public-key-as-secret",
        ),
        pytest.param(
            b"an-old-shared-secret-of-thirty-two-chars-or-more", id="old-shared-secret"
        ),
    ],
)
def test_hs256_tokens_are_refused(impl, secret):
    decode, _ = impl
    assert detail_of(decode, hs256_token(secret, _kid(KEY))) == (401, "Invalid token")


def test_unsigned_token_is_rejected(impl):
    decode, _ = impl
    unsigned = jwt.encode(
        {"sub": "u", "role": "admin", "type": "access", "exp": int(time.time()) + 600},
        None,
        algorithm="none",
        headers={"kid": _kid(KEY)},
    )
    assert detail_of(decode, unsigned) == (401, "Invalid token")


@pytest.mark.parametrize("garbage", ["", "x", "a.b.c", "Bearer"])
def test_garbage_is_rejected(impl, garbage):
    decode, _ = impl
    assert detail_of(decode, garbage) == (401, "Invalid token")


@pytest.fixture(scope="module")
def current_user(impl):
    return impl[1]


def test_bearer_header_gives_user_and_role(current_user):
    assert current_user(authorization=f"Bearer {token(role='admin')}") == (
        "user-1",
        "admin",
    )


@pytest.mark.parametrize(
    "header", [None, "", "Basic abc", "bearer " + "x", "Token abc"]
)
def test_missing_or_other_scheme_answers_missing_token(current_user, header):
    assert detail_of(current_user, header) == (401, "Missing token")


def test_bearer_with_bad_token_answers_invalid_token(current_user):
    assert detail_of(current_user, f"Bearer {token(type='refresh')}") == (
        401,
        "Invalid token",
    )


def test_dependency_reads_only_the_authorization_header(current_user):
    # The OpenAPI document of every service shows this one header parameter;
    # the shared dependency must keep it, or the drift check fails.
    app = FastAPI()

    @app.get("/me")
    def me(user: tuple = Depends(current_user)):
        return {"user_id": user[0], "role": user[1]}

    params = app.openapi()["paths"]["/me"]["get"]["parameters"]
    assert [(p["name"], p["in"], p.get("required", False)) for p in params] == [
        ("authorization", "header", False)
    ]


# ── Only in the shared package ────────────────────────────────────────────────

shared_only = pytest.mark.skipif(
    os.environ.get("TL_IMPL") == "service", reason="tests the package itself"
)


@shared_only
@pytest.mark.parametrize(
    "keys",
    [
        "",
        " , ",
        [],
        "not-base64-!!",
        _b64(b"too-short"),
        "an-old-shared-secret-of-thirty-two-chars-or-more",
    ],
)
def test_verifier_refuses_no_key_or_a_key_that_is_not_an_ed25519_public_key(keys):
    from techlearn_common.auth import AccessTokenVerifier

    with pytest.raises(ValueError):
        AccessTokenVerifier(keys)


@shared_only
def test_key_ids_are_computed_from_the_public_key():
    from techlearn_common.auth import (
        AccessTokenVerifier,
        key_id,
        load_private_key,
        public_key_text,
    )

    seed = _b64(KEY.private_bytes_raw())
    private = load_private_key(seed)
    assert public_key_text(private) == _public_text(KEY)
    assert key_id(private) == key_id(private.public_key()) == _kid(KEY)
    assert AccessTokenVerifier(
        f" {_public_text(KEY)} , {_public_text(OLD_KEY)} "
    ).key_ids == [_kid(KEY), _kid(OLD_KEY)]


@shared_only
def test_current_claims_include_the_session_id():
    from techlearn_common.auth import AccessTokenVerifier

    claims = AccessTokenVerifier(PUBLIC_KEYS).current_claims(
        authorization=f"Bearer {token()}"
    )
    assert claims["sid"] == "session-1"


@shared_only
def test_require_admin():
    from techlearn_common.auth import require_admin

    require_admin("admin")
    for role in ("editor", "author", "learner", "", None):
        assert detail_of(require_admin, role) == (403, "Admin only")
