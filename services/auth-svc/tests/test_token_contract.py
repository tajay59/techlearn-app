"""auth-svc signs tokens with its private key; every other service checks them
with the public key and the shared package (ADR-0028, ADR-0029). The two must
agree: an access token from here passes another service's check, names its key,
and a refresh token never passes (TAD RISK-8).
"""
import jwt
import pytest
from fastapi import HTTPException

from config import settings
from techlearn_common.auth import AccessTokenVerifier, key_id, load_private_key, load_public_key
from utils.jwt import create_access_token, create_refresh_token


@pytest.fixture
def verifier():
    # What another service configures: only the public key.
    return AccessTokenVerifier(settings.token_public_keys)


def test_the_test_pair_matches_and_the_token_names_its_key():
    token = create_access_token({"sub": "user-1", "role": "editor"})
    header = jwt.get_unverified_header(token)
    assert header["alg"] == "EdDSA"
    assert header["kid"] == key_id(load_private_key(settings.token_signing_key))
    assert header["kid"] == key_id(load_public_key(settings.token_public_keys))


def test_access_token_from_auth_svc_passes_the_shared_check(verifier):
    claims = verifier.decode(create_access_token({"sub": "user-1", "role": "editor"}))
    assert (claims["sub"], claims["role"], claims["type"]) == ("user-1", "editor", "access")


def test_refresh_token_from_auth_svc_fails_the_shared_check(verifier):
    with pytest.raises(HTTPException) as e:
        verifier.decode(create_refresh_token({"sub": "user-1", "role": "editor"}))
    assert (e.value.status_code, e.value.detail) == (401, "Invalid token")
