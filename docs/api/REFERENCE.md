# TechLearn: Generated API Reference

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](../PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-16. Records the product owner's decisions of 2026-12-16 (section 2) and the defaults chosen while writing (section 10). No questions remain open |
| **Describes** | `main` at `c6ca915`: each service's FastAPI app, `scripts/api/` (on the `docs/prd` branch until it merges) and the files in this folder. No route or model changed between `07cb12e`, where the files were built, and `c6ca915`, so they are still current |
| **Related** | [API and Event Specification](README.md) (#5) · [CHANGELOG.md](CHANGELOG.md) · [ENDPOINTS.md](ENDPOINTS.md) · [Contribution Guide](../CONTRIBUTING.md) · Security and Threat Model · Roadmap |

This document says where TechLearn's API reference comes from, how to read it, how it is kept in step with the code, and when it is published. It is #14 in the documentation index.

The reference itself isn't written by hand. FastAPI builds an OpenAPI schema from each service's routes and Pydantic models. The API specification (#5) adds what the code can't say (roles, rate limits, error responses), and commits the result to this folder. This document covers the tools and rules around that output.

## Contents

1. [Summary](#1-summary)
2. [Decisions of 2026-12-16](#2-decisions-of-2026-12-16)
3. [What is generated, and from what](#3-what-is-generated-and-from-what)
4. [Reading the reference](#4-reading-the-reference)
5. [Keeping it current](#5-keeping-it-current)
6. [The public reference (from contract 1.0.0)](#6-the-public-reference-from-contract-100)
7. [The services' built-in pages](#7-the-services-built-in-pages)
8. [Findings](#8-findings)
9. [Follow-ups for other documents](#9-follow-ups-for-other-documents)
10. [Defaults chosen while writing](#10-defaults-chosen-while-writing)
11. [Coverage of the index's requirements](#11-coverage-of-the-indexs-requirements)

---

## 1. Summary

- **The reference is the nine `*.openapi.yaml` files in this folder**, plus [ENDPOINTS.md](ENDPOINTS.md) as a one-page list. They are generated from the code and a reviewed supplement per service ([README](README.md) section 3), so they say more than FastAPI's own `/docs` pages: who may call each route, its rate limit and its error responses.
- **Developers read them with any local viewer** (GR-1). Don't paste them into online editors: the contract is private until 1.0.0.
- **A pull request that changes a route rebuilds the files** (Contribution Guide CD-8). A CI check fails when they are out of date (API A-1; since 2026-12-21).
- **The whole contract is published on the site, at `/developers/api/`** (GR-2, section 6), built from the same files, so the public-API policy has a public reference from its first day.
- **The services' built-in `/docs`, `/redoc` and `/openapi.json` pages are turned off in production** and stay on in development (GR-3).

---

## 2. Decisions of 2026-12-16

The product owner made these decisions on 2026-12-16, in answer to questions asked while this document was written.

| ID | Question | Decision |
|---|---|---|
| GR-1 | How do developers browse the reference? | **Any local viewer, as today.** This document says how (section 4) and warns against pasting the files into online editors. No new container or build step |
| GR-2 | When is a reference published on the site? | **With contract 1.0.0** (the end of Phase 1, roadmap P1-23): the whole contract, admin routes included, so the public-API policy (A-4) has a public reference from its first day |
| GR-3 | What happens to each service's built-in `/docs`, `/redoc` and `/openapi.json`? | **Off in production, on in development.** One setting per service. `app.openapi()`, the smoke test and the spec build keep working, because they build the schema in code, not over HTTP |

---

## 3. What is generated, and from what

```mermaid
flowchart LR
  C["Routes and Pydantic models<br/>in each service"] -->|"app.openapi()"| E["export_openapi.py<br/>inside the service image"]
  S["supplements/*.yaml<br/>roles, errors, shapes"] --> B
  K["kong/kong.yml<br/>routes, rate limits"] --> B
  E --> B["build_openapi.py"]
  B --> O["service.openapi.yaml × 9"]
  B --> L["ENDPOINTS.md"]
  C -.->|"FastAPI, at run time"| F["/docs, /redoc, /openapi.json<br/>on each service's own port"]
```

| Output | Made by | Holds | Where to read it |
|---|---|---|---|
| `<service>.openapi.yaml` (9 files) | `scripts/api/build-all.sh` | Every operation: parameters, request and response bodies, roles (`x-roles`), access rules (`x-access`), rate limits (`x-rate-limit`), the Kong route, the code behind it (`x-source`) | Section 4 |
| [ENDPOINTS.md](ENDPOINTS.md) | The same build | One line per operation: method, path, summary, roles, rate limit | On GitHub, or any Markdown viewer |
| [events.asyncapi.yaml](events.asyncapi.yaml) | Written by hand ([README](README.md) section 3) | Kafka topics, Redis channels, WebSockets, the progress stream, MQTT | An AsyncAPI viewer (section 4) |
| A service's `/openapi.json` | FastAPI, at run time | The schema straight from the code, without the supplement | Inside the Docker network only (section 7) |
| A service's `/docs` and `/redoc` | FastAPI, at run time | Swagger UI and ReDoc pages for that schema; you can try requests | Inside the Docker network only |
| `tests/service_smoke` | pytest | Checks that each app's schema builds and that no route is duplicated | CI |

The committed files are the reference to use. A service's own `/openapi.json` comes from the same code, but without the roles, rate limits and error responses, and 93 of the 127 operations have no response shape there (API-5).

---

## 4. Reading the reference

Decision GR-1: use any viewer that runs on your own machine.

**Before contract 1.0.0, the contract is private.** Online editors and validators can send what you paste to a third party, and their "generate code" features always do. Open the files locally instead:

| Viewer | How | Licence and cost |
|---|---|---|
| Swagger UI in a one-off container | From the repository root (in Git Bash, prefix `MSYS_NO_PATHCONV=1`):<br/>`docker run --rm -p 8081:8080 -v ./docs/api:/usr/share/nginx/html/specs:ro -e URLS="[{url:'specs/tutorial-svc.openapi.yaml',name:'tutorial-svc'},{url:'specs/auth-svc.openapi.yaml',name:'auth-svc'}]" swaggerapi/swagger-ui`<br/>then open <http://localhost:8081> and pick a service at the top. Add the other seven to `URLS` the same way | Apache 2.0, free. Nothing leaves your machine. Stop it with Ctrl+C |
| Redocly CLI, one HTML page per service | `npx @redocly/cli@<version> build-docs docs/api/tutorial-svc.openapi.yaml -o <scratch folder>/tutorial-svc.html`, then open the page. Pin a version; don't write the output into the repository | MIT, free; needs Node |
| A VS Code extension that previews OpenAPI files locally | Open the YAML file and use the extension's preview | Check the extension's licence and that its preview doesn't upload the file |
| GitHub | [ENDPOINTS.md](ENDPOINTS.md) renders as a table; the YAML files can be read as text | Free |
| AsyncAPI files | A local AsyncAPI viewer; AsyncAPI Studio only if it runs in your browser without uploading | Apache 2.0 tools, free |

To see a running service's live schema, ask the service from inside its container (it isn't routed through Kong):

```sh
docker compose exec tutorial-svc python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8003/openapi.json').read().decode())"
```

From contract 1.0.0, the published reference (section 6) is also there to read.

---

## 5. Keeping it current

**When.** A pull request that adds, removes or changes a route, a request or response model, a role check or a Kong route rebuilds the files in the same pull request, and records the change in [CHANGELOG.md](CHANGELOG.md) (Contribution Guide CD-8, section 9).

**How.**

```sh
scripts/api/build-all.sh            # rebuild the nine files and ENDPOINTS.md (needs Docker)
CHECK=1 scripts/api/build-all.sh    # only check: fails and shows the difference if a file is out of date
```

The build runs each service's `app.openapi()` inside that service's own image, so it sees exactly the code that ships. It fails when ([README](README.md) section 3):

- a route has no supplement entry, or a supplement entry has no route;
- Kong doesn't route an operation to its service, unless the supplement marks it internal;
- a supplement describes a request or response shape that the code already declares (the code wins, so the entry must go);
- a reference points nowhere, or two schemas share a name.

**Catching drift in CI (REF-2, since 2026-12-21).** API decision A-1 calls for the check on every pull request. Each service's test job exports the schema from the environment it already has and compares it with the committed file, and the shared package's job checks `ENDPOINTS.md`. That adds no image builds (GD-1 planned it in the stack smoke-test job for that reason) and takes a few seconds per service. When it fails, run the build by hand and commit the result.

**What "current" means.** The files describe the code at the commit named in [README](README.md) section 3. When the build is rerun on a newer `main`, that commit changes with it. Between `07cb12e` and `c6ca915` no route, response model or Kong route changed (PR #22 changed only storage, Kafka and index code), so the files still describe `main`.

---

## 6. The public reference

Decision GR-2: the whole contract is published on the site, as part of roadmap item P1-23, so that contract 1.0.0 has a public reference from its first day.

| | |
|---|---|
| **Where** | `https://tutorials.yanacreations.com/developers/api/` (GD-2), linked from the site footer |
| **What** | A page per service, rendered from the committed `*.openapi.yaml` files, admin and staff routes included, each with its roles; the event contract (`events.asyncapi.yaml`); the [change policy](README.md#10-change-policy) and the [changelog](CHANGELOG.md); the raw YAML files to download |
| **What is left out** | Details that are about the code, not the contract (GD-3): `x-source` (the file and function behind each route), the Kong route names, and the eight internal health-check operations that Kong doesn't route |
| **How it is built** | At image build time, from the files in `docs/api/`, into the nginx image, the same way the nginx config already enters it: as a named build context (`--build-context apidocs=./docs/api`). `frontend/scripts/build-api-reference.mjs` writes the pages; `npm run build` runs it. Redoc (MIT, free) draws the specifications in the browser; it is copied from its npm package, with no script from a CDN and its telemetry off (Contribution Guide, section 6.4; Security TH-13 to TH-16) (GD-4) |
| **Version shown** | The contract version in the release that is deployed. Older versions stay readable in the changelog and in git; the site shows only the current one (GD-5) |
| **Security** | Publishing the admin routes tells an attacker nothing they can use without an admin's token: every route checks the role on the server (Security model). The pages have a policy of their own in `nginx/nginx.conf`, stricter than the site's: scripts, styles and connections of TechLearn's own address only |

A pull request that changes the contract after 1.0.0 changes the public reference in the same release, because both come from the same files.

---

## 7. The services' built-in pages

Every FastAPI app serves three pages unless told not to: `/docs` (Swagger UI), `/redoc` (ReDoc) and `/openapi.json`. Until #50, all nine services served them in every environment. Kong routes only `/api/v1/…` and `/media/…`, so they can be reached only from inside the Docker network. When opened, `/docs` loads Swagger UI's scripts from a CDN.

Decision GR-3 turns them off in production:

- Each service reads a setting, `API_DOCS_ENABLED` (GD-6), in its `config.py`. When it is false, the app is created with `docs_url=None`, `redoc_url=None` and `openapi_url=None`.
- The default is `false`, so a service that isn't told otherwise exposes nothing. `docker-compose.yml` (development) sets it to `true`. Production runs `docker-compose.prod.yml` layered over `docker-compose.yml`, so it sets it back to `false` for every service.
- `app.openapi()` still builds the schema in code, so the service smoke test and `scripts/api/` keep working.
- In development, open a service's pages from inside its container (section 4), or through a temporary port you don't commit (`docker-compose.override.yml`).

This is defence in depth: anything that gets inside the network (a compromised container, a request forged from a service) finds less to read. It is part of roadmap item P1-12 (GD-7).

---

## 8. Findings

| ID | Severity | Status | Finding | Effect | Fix |
|---|---|---|---|---|---|
| REF-1 | Low | Fixed in #50 | All nine services serve `/docs`, `/redoc` and `/openapi.json` in production. `/docs` pulls Swagger UI from a CDN | Anything inside the network can read the full schema; one more page loads third-party scripts | GR-3 (section 7; roadmap P1-12) |
| REF-2 | Medium | Fixed 2026-12-21 (P1-20) | The drift check of API decision A-1 wasn't in CI | A pull request can change a route without updating the reference, and nothing fails | The CI step of section 5 (roadmap P1-23) |
| REF-3 | Medium | Fixed (P1-23) | No reference was published, though the public-API policy starts at contract 1.0.0 | Integrators would have had no reference to rely on | GR-2 (section 6; roadmap P1-23) |
| REF-4 | Low | Open | 93 of the 127 operations declare no response model, so the code's own schema doesn't say what they return (API-5) | The supplements have to describe those responses by hand | New and changed routes declare one (Contribution Guide, section 5.3); the rest as they are touched |

---

## 9. Follow-ups for other documents

| Document | Change | Owner |
|---|---|---|
| Roadmap | P1-23 includes the public reference and the drift check; P1-12 includes turning the built-in pages off (done with this document) | This document |
| [API README](README.md) section 1 | Points here for viewing the files, instead of naming online editors (done with this document) | This document |
| [Contribution Guide](../CONTRIBUTING.md) section 4.5 | The "API files up to date" check points here (done with this document) | This document |
| Security and Threat Model | The built-in pages (REF-1) and the published contract are noted where the API surface is described | Whoever next revises it |
| `docker-compose.yml`, `docker-compose.prod.yml`, each service's `config.py` | `API_DOCS_ENABLED` (done in #50; `.env.example` doesn't need it, because the Compose files set it) | P1-12 |

---

## 10. Defaults chosen while writing

| ID | Default |
|---|---|
| GD-1 | The drift check runs in the stack smoke-test job after the images are built, only when `services/`, `kong/` or `docs/api/` change, so it builds nothing extra |
| GD-2 | The public reference lives at `/developers/api/` on the production site, linked from the footer |
| GD-3 | The public build removes `x-source`, Kong route names and the internal health checks: they describe the code, not the contract |
| GD-4 | The public pages are made at build time; Redoc, served with them, draws the specifications in the browser; no CDN. The AsyncAPI file, the change policy and the changelog are published beside them |
| GD-5 | The site shows only the deployed contract version; older ones live in the changelog and in git |
| GD-6 | The setting is named `API_DOCS_ENABLED`, `false` unless set, `true` in `docker-compose.yml` |
| GD-7 | Turning the built-in pages off belongs to roadmap item P1-12 (smaller security gaps) |

---

## 11. Coverage of the index's requirements

| The index asks for | Where |
|---|---|
| Interactive documentation generated from the code | Sections 3 and 4 |
| `/docs` and `/openapi.json` per service, reachable only inside the Docker network | Sections 3 and 7 |
| `app.openapi()` used to build the schema in code | Sections 3 and 5 |
| Always-current documentation of the running code | Section 5 |
| Comparing it with the API Specification (#5) catches drift | Section 5 |
