# pyright: strict
"""Access-token check for this service's own routes, from the shared package
(libs/techlearn-common, ADR-0028).

auth-svc signs the tokens (utils/jwt.py) and checks them with its own public
key. TOKEN_PUBLIC_KEYS adds more keys during a key change (ADR-0029): until the
old key's last tokens expire, both are accepted here as everywhere else.
"""

from config import settings
from techlearn_common.auth import AccessTokenVerifier, load_private_key, public_key_text

_own = public_key_text(load_private_key(settings.token_signing_key))
_extra = [k.strip() for k in settings.token_public_keys.split(",") if k.strip()]
verifier = AccessTokenVerifier([_own, *_extra])
decode_access_token = verifier.decode
get_current_user = verifier.current_user
get_current_claims = verifier.current_claims
