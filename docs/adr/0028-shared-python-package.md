# ADR-0028: A shared Python package for the services' common code

| | |
|---|---|
| **Status** | Accepted 2026-12-21 |
| **Implementation** | Built. 2026-12-21: `libs/techlearn-common` with the token check, the MongoDB connection and the Kafka producer (roadmap P1-4). 2026-12-22: the security-headers middleware and the health endpoint (`techlearn_common.web`), logging (`techlearn_common.logs`) and the Kafka consumer (`techlearn_common.consumer`), and mqtt-svc's MongoDB connection, which was its own on Motor |
| **Date** | 2026-12-21 |
| **Deciders** | The product owner |
| **Requirements** | TAD RISK-8, RISK-19 |
| **Related** | [ADR-0002](0002-services-by-domain-with-kafka-events.md) (which named this as the first step if copied code became the bigger cost), [ADR-0022](0022-python-lock-files-with-uv.md) |

## Context

Nine services copy the same helpers: the Bearer-token check (`utils/auth.py`), the MongoDB client, the Kafka producer, the security-headers middleware and the health endpoint. A fix has to be made in every copy in the same pull request (CONTRIBUTING 5.8), and a missed copy is a security bug: the refresh-token fix (RISK-8) had to go into six files.

The next roadmap items change the token check again: session records and short access tokens (P1-6), then signing with a private key in auth-svc only (P1-7). Made nine times, each is nine chances to miss one.

Constraints:

- Each service keeps its own `uv.lock`, which Dependabot updates per folder (ADR-0022).
- Each image is built from its own folder (`services/<name>`), in CI, in the release workflow and with `docker compose build`.
- Data and migration scripts run in the containers from `/app` (`docker exec … python -`), and tutorial-svc's development container mounts its folder there.

## Options considered

1. **A uv workspace** over all services. One lock for the whole repository, so one service's update moves every other's; Dependabot's per-folder updates and the per-service locks of ADR-0022 go.
2. **A path dependency in each service.** `libs/techlearn-common` is a normal package; each service lists it with `[tool.uv.sources] techlearn-common = { path = "../../libs/techlearn-common", editable = true }` and pins its dependencies in its own lock. Images get the folder as a second build context, as the frontend already gets `nginx/`.
3. **A published package** on a private index. A version to bump and publish for every change, and an index to run.
4. **A script that copies the files into each service.** Still nine copies in git; the check only moves to CI.

## Decision

Accepted on 2026-12-21: option 2.

- The package lives in `libs/techlearn-common` (source in `src/techlearn_common/`), with its own tests and lock file for its CI job.
- Each service that uses it lists it as an editable path dependency, so tests in a checkout always run the current code.
- Every service image gets the folder as the build context `common`: `additional_contexts` in `docker-compose.yml`, `build-contexts` in the release workflow, `--build-context` in `scripts/api/build-all.sh`. The Dockerfile copies it to `/build/libs/techlearn-common`, installs the dependencies from `/build/services/app` (so the relative path resolves) with `--no-editable`, then deletes `/build`. The service itself stays in `/app`. The Dockerfile also copies the package's `log_config.json` to `/etc/techlearn/`, for uvicorn (`UVICORN_LOG_CONFIG`).
- The package takes what differs between services as arguments (the signing key, the database address and name, the topics) instead of reading their settings. Its dependencies are split into extras (`auth`, `kafka`, `mongo`), so a service installs only the libraries of the parts it uses. Each service keeps a short module, such as `utils/auth.py`, `db/mongodb.py` or `kafka/producer.py`, that configures it; the routers import from there as before.

## Consequences

- A fix to the token check is made once. Every service that uses the package runs its token tests through its own `utils/auth.py` in CI, so a service that configures it wrongly fails.
- A change to the package reaches every image at the next release; the release workflow already rebuilds every image on each push to `main`.
- A new dependency of the package must be added to every service's lock (`uv lock` in each folder), and the package's own lock is updated by Dependabot with the services' (`/libs/*`).
- Building one image by hand needs the extra context: `docker build --build-context common=./libs/techlearn-common services/<name>`. `docker compose build` handles it.
- auth-svc signs tokens, so it uses the package for MongoDB and Kafka but not for the token check; a contract test checks that its tokens pass the shared check and its refresh tokens fail it.
