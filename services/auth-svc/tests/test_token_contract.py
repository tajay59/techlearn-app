"""auth-svc signs tokens; every other service checks them with the shared
package (libs/techlearn-common, ADR-0028). The two must agree: an access token
from here passes the shared check, and a refresh token never does (TAD RISK-8).

auth-svc doesn't depend on the shared package, so the test loads it from the
repository; it runs wherever the repository layout is there (CI, a checkout).
"""
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

_COMMON = Path(__file__).resolve().parents[3] / "libs" / "techlearn-common" / "src"
if not _COMMON.is_dir():
    pytest.skip("libs/techlearn-common is not next to services/", allow_module_level=True)
sys.path.insert(0, str(_COMMON))

from config import settings  # noqa: E402
from techlearn_common.auth import AccessTokenVerifier  # noqa: E402
from utils.jwt import create_access_token, create_refresh_token  # noqa: E402


@pytest.fixture
def verifier():
    return AccessTokenVerifier(settings.secret_key)


def test_access_token_from_auth_svc_passes_the_shared_check(verifier):
    claims = verifier.decode(create_access_token({"sub": "user-1", "role": "editor"}))
    assert (claims["sub"], claims["role"], claims["type"]) == ("user-1", "editor", "access")


def test_refresh_token_from_auth_svc_fails_the_shared_check(verifier):
    with pytest.raises(HTTPException) as e:
        verifier.decode(create_refresh_token({"sub": "user-1", "role": "editor"}))
    assert (e.value.status_code, e.value.detail) == (401, "Invalid token")
