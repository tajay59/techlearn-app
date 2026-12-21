"""Bearer-token check, from the shared package (libs/techlearn-common, ADR-0028).

Only access tokens are accepted; a refresh token never works as a Bearer token
(TAD RISK-8). The routers import `get_current_user` from here.
"""
from techlearn_common.auth import AccessTokenVerifier, require_admin  # noqa: F401
from config import settings

verifier = AccessTokenVerifier(settings.secret_key)
decode_access_token = verifier.decode
get_current_user = verifier.current_user
