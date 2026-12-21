# techlearn-common

Code shared by TechLearn's Python services, instead of a copy in each one ([ADR-0028](../../docs/adr/0028-shared-python-package.md), roadmap P1-4).

| Module | Extra | What it holds |
|---|---|---|
| `techlearn_common.auth` | `auth` | `AccessTokenVerifier`: the access-token check and the `get_current_user` dependency; `require_admin` |
| `techlearn_common.mongo` | `mongo` | `MongoConnection`: the service's PyMongo async client, with the same timeouts and pool sizes everywhere; `connect`, `disconnect`, `get_db`, `ping` |

The Kafka producer follows in a later pull request.

## Using it in a service

`pyproject.toml` lists it as a path dependency:

```toml
dependencies = ["techlearn-common[auth,mongo]", ...]  # the extras it uses

[tool.uv.sources]
techlearn-common = { path = "../../libs/techlearn-common", editable = true }
```

The service configures each part in a short module of its own, and the rest of its code imports from there as before. `utils/auth.py`:

```python
from techlearn_common.auth import AccessTokenVerifier, require_admin
from config import settings

verifier = AccessTokenVerifier(settings.secret_key)
decode_access_token = verifier.decode
get_current_user = verifier.current_user
```

`db/mongodb.py`:

```python
from techlearn_common.mongo import MongoConnection
from config import settings

mongo = MongoConnection(settings.mongo_uri, settings.mongo_db_name)
connect = mongo.connect
disconnect = mongo.disconnect
get_db = mongo.get_db
ping = mongo.ping
```

The images get this folder as a second build context named `common` (`additional_contexts` in `docker-compose.yml`, `build-contexts` in the release workflow). The Dockerfile copies it to `/build/libs/techlearn-common`, installs the service's dependencies from `/build/services/app`, where `../../libs/techlearn-common` points to it, with `--no-editable`, then deletes `/build`.

## Changing it

A change here reaches every service, so run every service's tests, not only this folder's:

```sh
cd libs/techlearn-common && uv run --all-extras pytest -q
```

A new dependency goes into the extra that needs it in `pyproject.toml` here, then `uv lock` in this folder and in every service folder.
