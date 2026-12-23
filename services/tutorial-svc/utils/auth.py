# pyright: strict
"""Bearer-token check, from the shared package (libs/techlearn-common, ADR-0028).

Access tokens are checked with auth-svc's public key(s), EdDSA only (ADR-0029);
this service can't sign one. Only access tokens are accepted; a refresh token
never works as a Bearer token (TAD RISK-8). The routers import
`get_current_user` from here.
"""

from config import settings
from techlearn_common.auth import AccessTokenVerifier
from techlearn_common.auth import require_admin as require_admin

verifier = AccessTokenVerifier(settings.token_public_keys)
decode_access_token = verifier.decode
get_current_user = verifier.current_user
get_current_claims = verifier.current_claims
