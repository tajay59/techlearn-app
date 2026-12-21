# techlearn-common

Code shared by TechLearn's Python services, instead of a copy in each one ([ADR-0028](../../docs/adr/0028-shared-python-package.md), roadmap P1-4).

| Module | What it holds |
|---|---|
| `techlearn_common.auth` | `AccessTokenVerifier`: the access-token check and the `get_current_user` dependency; `require_admin` |

Database and Kafka helpers follow in later pull requests.

## Using it in a service

`pyproject.toml` lists it as a path dependency:

```toml
dependencies = ["techlearn-common", ...]

[tool.uv.sources]
techlearn-common = { path = "../../libs/techlearn-common", editable = true }
```

The service's `utils/auth.py` makes the verifier with its own key, and the routers import from there as before:

```python
from techlearn_common.auth import AccessTokenVerifier, require_admin
from config import settings

verifier = AccessTokenVerifier(settings.secret_key)
decode_access_token = verifier.decode
get_current_user = verifier.current_user
```

The images get this folder as a second build context named `common` (`additional_contexts` in `docker-compose.yml`, `build-contexts` in the release workflow). The Dockerfile copies it to `/libs/techlearn-common`, which is where `../../libs/techlearn-common` points from `/app`.

## Changing it

A change here reaches every service, so run every service's tests, not only this folder's:

```sh
cd libs/techlearn-common && uv run pytest -q
```

A new dependency goes into `pyproject.toml` here, then `uv lock` in this folder and in every service folder.
