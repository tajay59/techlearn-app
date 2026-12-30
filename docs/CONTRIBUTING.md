# TechLearn: Coding Standards and Contribution Guide

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-16. Records the product owner's decisions of 2026-12-16 (section 2) and the defaults chosen while writing (section 17). No questions remain open. 2026-12-17: the changelog and release rules added to sections 4.4, 4.5, 4.8, 4.9, 9 and 14, as decided in [CHANGELOG.md](../CHANGELOG.md) (CL-1 to CL-9) |
| **Describes** | `main` at `c6ca915` (2026-12-16, PR #22): `ruff.toml`, `.github/workflows/`, `.github/dependabot.yml`, `.gitattributes`, `.gitignore`, each service's `pyproject.toml`, `frontend/package.json` and `tsconfig.json`, and the repository's GitHub settings. Roadmap item P1-24 has since set up all the tools decided here (section 13) |
| **Related** | [CLAUDE.md](../CLAUDE.md) · TAD · [API and Event Specification](api/README.md) · [Data Schema](DATA_SCHEMA.md) · [Design Brief](DESIGN_BRIEF.md) · Security and Threat Model · [Test Strategy](TEST_STRATEGY.md) · Infrastructure Plan · Roadmap · deployment.md · [ADR-0022](adr/0022-python-lock-files-with-uv.md) · [ADR-0025](adr/0025-vuetify-only-component-library.md) |

This guide sets the rules for writing, reviewing and merging TechLearn's code: the style and the tools that check it, how a change gets from a branch to production, the conventions each part of the code follows, and what never goes into git. It applies to everyone who changes the repository, including Claude Code sessions.

[CLAUDE.md](../CLAUDE.md) stays the quick reference for commands and architecture, and Claude Code loads it in every session. This guide holds the rules. Where the two disagree, this guide wins, and the pull request that finds the difference fixes CLAUDE.md.

A rule marked **(planned)** names a tool that is decided but isn't set up yet. Until it is, follow that rule by hand.

## Contents

1. [Summary](#1-summary)
2. [Decisions of 2026-12-16](#2-decisions-of-2026-12-16)
3. [Repository layout](#3-repository-layout)
4. [From branch to production](#4-from-branch-to-production)
5. [Python standards](#5-python-standards)
6. [Frontend standards](#6-frontend-standards)
7. [Adding a block type](#7-adding-a-block-type)
8. [Tests in every pull request](#8-tests-in-every-pull-request)
9. [Documentation in every pull request](#9-documentation-in-every-pull-request)
10. [Secrets](#10-secrets)
11. [Dependencies](#11-dependencies)
12. [Working with Claude Code](#12-working-with-claude-code)
13. [Setting up the tools](#13-setting-up-the-tools)
14. [Pull-request template and review checklist](#14-pull-request-template-and-review-checklist)
15. [Findings](#15-findings)
16. [Follow-ups for other documents](#16-follow-ups-for-other-documents)
17. [Defaults chosen while writing](#17-defaults-chosen-while-writing)
18. [Coverage of the index's requirements](#18-coverage-of-the-indexs-requirements)

---

## 1. Summary

- **How a change gets in.** Work on a branch, open a pull request to `main`, and get CI green and a Claude Code review. The owner then reads the change and squash-merges it. A merge publishes images. Only a release reaches production: the merge of a release pull request, or the owner by hand (section 4.8).
- **Who decides.** Claude Code writes and reviews. Only the owner merges and deploys (CD-5). `main` isn't protected by GitHub on the Free plan, so these rules hold because they are followed (CD-2).
- **Style is checked by tools, not by reviewers.** Today the checks are `ruff format`, ruff check (six rule groups and a chosen set of security rules), pyright against its baseline (in strict mode for the critical modules), `vue-tsc` in strict mode, ESLint, Prettier and gitleaks. pre-commit runs all of them on each commit, and CI runs them again (CD-1, CD-6, CD-7).
- **Every pull request brings its tests** (Test Strategy TD-6) **and updates the documents it makes stale** (CD-8).
- **Dependencies are permissively licensed** if they ship in the product; anything paid needs the owner's approval first (CD-4).
- **Never in git:** `.env`, keys, tokens, passwords, backups, production data (section 10).

---

## 2. Decisions of 2026-12-16

The product owner made these decisions on 2026-12-16, in answer to questions asked while this guide was written.

| ID | Question | Decision |
|---|---|---|
| CD-1 | Which tools check formatting and style? | **ruff format, ESLint and Prettier.** Python: `ruff format`, and more ruff rule groups added one at a time (imports, pyupgrade, bugbear, a chosen set of security rules), each at zero findings when it is added. Frontend: ESLint with `eslint-plugin-vue` and `typescript-eslint`, and Prettier. All MIT and free. One reformatting pull request per area, listed in `.git-blame-ignore-revs` so that `git blame` skips it. CI checks formatting |
| CD-2 | How is `main` protected? | **Branch protection, since 2026-12-22** (the repository is public, so GitHub's Free plan allows it). A pull request merges only when the 18 checks of CI and PR checks have passed: Dependency scan, Frontend, Python lint, Secret scan, pre-commit, Shared package, Stack smoke test, one Service smoke per service, Changelog entry and PR title. Branches needn't be up to date with `main`, no approval is required, force-pushes and deleting `main` are refused, and the owner (an admin) can still override. Auto-merge is on: `gh pr merge --auto --squash` merges once the checks pass. A CI job still reports when `main` itself goes red (CC-10). Until 2026-12-22 the repository was private and `main` relied on discipline alone. **Adding, renaming or removing a service** changes the Service smoke checks: update the required list (Settings › Branches) in the same change, or pull requests wait for a check that never reports |
| CD-3 | How are pull requests merged? | **Squash merge.** Each pull request becomes one commit on `main`, titled with the pull request's title in the commit convention (section 4.3). Branches are deleted after merging |
| CD-4 | Which licences may dependencies have? | **Permissive in the product.** Code that ships in an image or to the browser: MIT, BSD, Apache 2.0, ISC or similar; MPL 2.0 when used unmodified. GPL and AGPL only for tools that run beside the product and aren't shipped (e.g. k6). Anything that needs a paid licence or a licence key needs the owner's approval first. Every pull request that adds a dependency names its licence |
| CD-5 | What must happen before a merge? | **Claude reviews; the owner approves and merges.** Every pull request gets a Claude Code review (`/code-review`) before it is marked ready. Pull requests that touch the security-critical list (CC-12) also get `/security-review`. The owner reads the diff and the review's findings, ticks the template's checklist and merges. Claude never merges or deploys |
| CD-6 | Is Python type-checked? | **pyright, standard mode.** The same checker as VS Code's Pylance, so the editor and CI report the same errors. Standard mode for all code, strict for the critical modules of Test Strategy section 5. Today's errors are listed in a baseline that may only shrink. MIT, free |
| CD-7 | Do checks run before a push? | **The pre-commit framework.** pre-commit (MIT, free) runs on the changed files at each commit: ruff check and format, ESLint and Prettier, gitleaks, LF line endings, no file over 1 MB. CI runs the same configuration, so a skipped hook is still caught |
| CD-8 | When are the documents updated? | **In the same pull request.** A pull request that changes what a document describes (an endpoint, event, collection, flow, risk, deploy step) updates that document too, and marks any finding it fixes (e.g. "DATA-22: fixed 2026-12-16 by #22"). The template asks which documents it touched. The generated API files are rebuilt with `scripts/api/` in the same pull request |

---

## 3. Repository layout

| Path | What it holds | Notes |
|---|---|---|
| `frontend/` | The Vue 3 web app | `src/pages/` (one file per route), `src/components/{builder,viewer,admin,shared}/`, `src/stores/` (Pinia), `src/composables/`, `src/types/`, `src/utils/`, `src/schemas/`, `src/styles/`. `npm` with `package-lock.json` |
| `services/<name>-svc/` | One FastAPI service each (nine) | `main.py`, `config.py`, `db/`, `kafka/`, `routers/`, `models/`, `utils/`, `pyproject.toml` with `uv.lock`, `Dockerfile`. Each folder is its own Docker build context. Tests go in `tests/` (Test Strategy 4.1) |
| `libs/techlearn-common/` | The Python package the services share ([ADR-0028](adr/0028-shared-python-package.md)) | The token check, the MongoDB connection, the Kafka producer and consumer, logging, the security headers and the health endpoint. Services use it as a path dependency, asking for the parts they use (`techlearn-common[auth,kafka,mongo]`); each image gets the folder as the build context `common`. Its tests run in CI, and every service runs them through its own modules that configure it |
| `kong/kong.yml` | The API gateway: routes, methods, rate limits | DB-less; every API path prefix needs a route here (section 5.3) |
| `nginx/` | The front door: the SPA, `/api`, `/media`, the WebSockets | |
| `mongo/init/` | Scripts MongoDB runs on an empty volume: one database user per service | |
| `mosquitto/` | The development MQTT broker | |
| `docker-compose.yml`, `docker-compose.prod.yml`, `docker-compose.shared-host.yml` | The development stack, the production images, the shared server's limits | Selected by `COMPOSE_FILE` on the server (Infrastructure Plan section 6) |
| `scripts/` | `seed-admin.py`, `ci/` (the stack smoke test), `api/` (builds the OpenAPI files), `backup/`, and checking scripts | `scripts/api/` is on the `docs/prd` branch until it merges |
| `tests/` | Tests shared by every service (`service_smoke/`), files that two sides must agree on (`contracts/`), the API tests' MongoDB and Redis (`compose.test.yml`), the coverage floors (`coverage-critical.toml`) | Later `service_common/` and the end-to-end suite (Test Strategy section 4) |
| `docs/` | The documentation set, listed in DOCUMENTATION_INDEX.md | `adr/` holds the architecture decisions, `api/` the API and event specification |
| `designpages/` | The Mainline design prototypes the Design Brief is based on | Reference only; excluded from ruff |
| `changelog.d/` | Changelog entries waiting for a release, one file per pull request (section 4.4) | Joined into `CHANGELOG.md` by the release pull request |
| `.github/` | Workflows (`ci.yml`, `release.yml`) and Dependabot | |
| `.claude/` | Claude Code's project settings and reviewed skills | |

The [root README](../README.md), [frontend/README.md](../frontend/README.md) and a README in each service say what each part does and how to run it.

The root also holds files the app doesn't use: `run.py`, `HOW TO RUN.txt`, the root `requirements.txt` and `Docker cmds` (CLAUDE.md, "Stale material"; CON-8). Don't build on them, and don't add new files at the root without a reason.

**Line endings.** Every text file uses LF. `.gitattributes` forces it, because scripts and configuration files are mounted into Linux containers and CRLF breaks them (`/bin/sh^M: bad interpreter`), while the repository is edited on Windows. Only `.bat`, `.cmd` and `.ps1` files keep CRLF. Don't change `.gitattributes`, and set your editor to LF (`.editorconfig`, P1-24).

---

## 4. From branch to production

```mermaid
flowchart LR
  I[Issue] --> B[Branch from main]
  B --> C[Commits<br/>pre-commit hooks]
  C --> P[Pull request<br/>draft]
  P --> CI[CI checks]
  P --> R[Claude Code review<br/>+ security review if critical]
  CI --> O{Owner reads diff,<br/>findings, checklist}
  R --> O
  O -->|changes needed| C
  O -->|approve| M[Squash merge<br/>branch deleted]
  M --> RL[release.yml:<br/>images sha-commit,<br/>smoke test, :main]
  RL --> REL["Release pull request<br/>chore(release): vX.Y.Z<br/>then tag vX.Y.Z"]
  REL --> D[The server deploys it, or<br/>the owner by hand<br/>deployment.md]
```

### 4.1 Before starting

Work that takes more than an hour, or that comes from the roadmap, starts from a GitHub issue in the phase's milestone, with an area label and a size label (Roadmap RD-4, RC-8). Small fixes may go straight to a pull request. A security vulnerability is never described in an issue: it is recorded in the Security and Threat Model, and its fix goes through the roadmap (Test Strategy 8.1; GitHub offers no security advisories in private repositories).

### 4.2 Branches

- Branch from an up-to-date `main`. Name it `<type>/<topic>`, using the commit types of section 4.3: `fix/lock-expiry`, `feat/series-storage`, `docs/contributing`. Dependabot names its own branches.
- Keep branches short-lived: days, not weeks. To bring one up to date, merge `main` into it or rebase it; the squash merge hides either. Don't force-push a branch while its review is running without saying so in the pull request.
- Never commit straight to `main` (CD-2).

### 4.3 Commits and the commit convention

Commits follow [Conventional Commits](https://www.conventionalcommits.org/), as `main`'s history already mostly does. With squash merges (CD-3) the **pull request's title** becomes the commit on `main`, so the title is what must follow the convention; the branch's own commits are free-form, though the same style helps.

```
<type>(<scope>): <summary>

<body: why the change is needed and what it changes, wrapped at 72>

<footers: Fixes #123, BREAKING CHANGE: ..., Co-Authored-By: ...>
```

- **type:** `feat` (a new capability), `fix` (a bug), `docs`, `test`, `refactor` (no change in behaviour), `perf`, `build` (images, dependencies), `ci`, `chore` (anything else), `revert`.
- **scope** (optional): the area, e.g. a service's short name (`auth`, `tutorial`, `asset`, `mqtt`), `frontend`, `builder`, `viewer`, `kong`, `nginx`, `compose`, `mongo`, `deps`, `api`, `data`, `security`.
- **summary:** imperative and lower case, no full stop, at most 72 characters: `fix(data): keep shared upload files`.
- **Breaking changes** to the API or an event add `!` after the type or scope and a `BREAKING CHANGE:` footer. Under the public-API policy, a breaking change needs `/api/v2` or a deprecation first ([API README](api/README.md) section 10).
- Commits written with Claude Code carry its `Co-Authored-By:` trailer. GitHub keeps co-author trailers in the squash commit.

CI checks the pull request's title against this pattern (the *PR title* job, CC-11), and again when the title is edited. Dependabot's titles are exempt.

### 4.4 Pull requests

- Open the pull request early, as a draft, and mark it ready when CI is green and the Claude review is done (section 4.6).
- Fill in the template (section 14). Link the issue (`Fixes #123`) and say which documents changed.
- **Add the change to the changelog** in the same pull request, written for the people it affects rather than copied from the title: in a file of its own, `changelog.d/<branch name, / as ->.md`, holding what would stand under *Unreleased* in [CHANGELOG.md](../CHANGELOG.md) ([changelog.d/README.md](../changelog.d/README.md)). A file per branch means two pull requests never change the same lines, so they merge in any order without a rebase; editing CHANGELOG.md itself is for the release pull request and for corrections to released entries. Use Keep a Changelog's headings (*Added*, *Changed*, *Deprecated*, *Removed*, *Fixed*, *Security*), and add *Upgrade* when the server needs a step. Put finding and requirement IDs in brackets at the end. Leave it out only for a change no reader would notice (a typo, a comment), and label the pull request `no-changelog`. Dependabot's pull requests are exempt: the release pull request summarises them (changelog CL-6).
- **One concern per pull request.** Aim for under about 400 changed lines, not counting generated files, lock files or reformatting. Larger work is split into steps that each leave `main` working.
- Reformatting, renames and file moves go in their own pull request, never mixed with a change in behaviour.
- Generated files are committed with the change that causes them: `uv.lock`, `package-lock.json`, `src/typed-router.d.ts`, and the OpenAPI files and `ENDPOINTS.md` under `docs/api/`.

### 4.5 Checks

| Check | What it runs | Status |
|---|---|---|
| Python lint | `ruff check` (rules in `ruff.toml`) | In CI |
| Python format | `ruff format --check` | In CI (job *Python lint*, and pre-commit) |
| Python types | pyright 1.1.414 in each service's job and the shared package's: standard mode, and strict mode for the critical modules (section 5.1). The errors, counted per file and rule, may not exceed `tests/pyright-baseline.json` (`scripts/ci/pyright_gate.py`): 81 now, 290 when it was added, none in a critical module. Lower the baseline as they are fixed | In CI (CD-6) |
| Service tests (per service) | The shared smoke tests and the service's own `tests/`, after `uv sync --frozen`; API tests with a real MongoDB and Redis and a fake Kafka | In CI; the service tests as they're written (Test Strategy 4.1) |
| Frontend | `npm run type-check` (`vue-tsc`), `npm run test:coverage` (Vitest), `vite build`, the nginx config check | In CI |
| Frontend lint and format | ESLint (`npm run lint`: `eslint-plugin-vue`'s essential rules and typescript-eslint's recommended ones; errors fail, warnings are listed debts); Prettier (`npm run format:check`; `npm run format` fixes what it finds) | In CI (job *Frontend*); Prettier in pre-commit too |
| Secret scan | gitleaks over the pull request's commits | In CI |
| Stack smoke test | `scripts/ci/stack-smoke-test.sh`: builds every image, boots the production stack, runs the workflow checks; then `scripts/ci/browser-tests.sh` on the same stack | In CI |
| Pull request title | The commit convention (section 4.3): a known type, an optional lower-case scope, `!` for a breaking change, a summary of at most 72 characters without a full stop | In CI, `pr-checks.yml` (CC-11) |
| Changelog entry | A pull request that changes code, configuration or workflows but not `CHANGELOG.md` fails, unless it carries the `no-changelog` label or comes from Dependabot. Documentation alone (Markdown files, or anything under `docs/`) needs no entry | In CI, `pr-checks.yml` (changelog CL-6) |
| API files up to date | The same check as `CHECK=1 scripts/api/build-all.sh`, in each service's job, without Docker | In CI ([API README](api/README.md) A-1; [API reference](api/REFERENCE.md#5-keeping-it-current) section 5) |
| Coverage | The critical files of each service (`tests/coverage-critical.toml`) and of the frontend (`frontend/vitest.config.mts`) stay at or above their floor; the target is 90% | In CI (Test Strategy TD-2) |
| End-to-end, accessibility | Playwright in Chromium with axe ([e2e/README.md](../e2e/README.md)) | Yes, in the Stack smoke test check (Test Strategy TD-3, TD-7) |
| Dependency scan | `scripts/ci/osv-scan.sh`: osv-scanner over each service's `uv.lock` and the frontend's `package-lock.json`. `scripts/ci/scan-images.sh`: Trivy over the images the stack smoke test built, and over the release's images. Both fail on a High or Critical vulnerability that has a fix; `.trivyignore` lists the findings that don't apply, each with its reason | In CI from #50 (Security SC-9) |
| pre-commit | `pre-commit run --all-files`: the hooks of `.pre-commit-config.yaml` (CD-7). Today ruff check and ruff format, Prettier on `frontend/` and `e2e/` (the hooks install their own copy, so they need Node but not `node_modules`), LF line endings and no file over 1 MB. CI skips the gitleaks hook, which scans only staged changes: the secret scan covers the history | In CI (`ci.yml`, job `pre-commit`) |

Pull requests that change only documentation skip the service, frontend, stack and end-to-end jobs; ruff and gitleaks still run (Infrastructure Plan ID-3).

Run the same checks locally before pushing; the commands are in CLAUDE.md ("Checks").

**API tests** need MongoDB and Redis. Start the test ones, which run beside the development stack on other ports, and tell the tests where they are:

```sh
docker compose -f tests/compose.test.yml up -d --wait
export TEST_MONGO_URI=mongodb://127.0.0.1:27018 TEST_REDIS_URL=redis://127.0.0.1:6380/0
cd services/tutorial-svc && uv run --frozen python -m pytest tests/api -q
docker compose -f tests/compose.test.yml down        # from the repository root
```

A test's app signs in to Redis as the service's own user, with the rights in `redis/*.users`. `NoPermissionError` means that the code uses a key or a command that isn't there yet: add it. What only a test does (look at all keys, let time pass) goes through `any_redis()` from `techlearn_common.testing`.

In PowerShell, set them with `$env:TEST_MONGO_URI = "mongodb://127.0.0.1:27018"` and the same for `TEST_REDIS_URL`. Never point them at a database you want to keep: each test drops its own database and empties Redis. Without them the API tests are skipped. Run one service at a time, because they share Redis. To see what CI's coverage check sees, add `--cov --cov-report=` to the service's whole test run, then run `uv run --frozen python ../../scripts/ci/coverage_gate.py tutorial-svc`.

To give a service its first API tests, copy `tests/conftest.py` and the shape of `tests/api/` from user-svc. The fixtures are described at the top of `libs/techlearn-common/src/techlearn_common/testing.py`.

**Frontend tests** are `*.spec.ts` files beside the code they test: `npm run test`, or `npm run test:watch` while working. If a block type or its default props change, run `npm run test -- -u BuilderPalette` and commit `tests/contracts/palette-page-tree.json`. Once pre-commit is set up, `pre-commit run --all-files` runs every hook.

### 4.6 Review (CD-5)

1. **Claude Code review.** Run `/code-review` on the branch before marking the pull request ready. Fix the findings, or answer each one in the pull request with the reason it doesn't apply.
2. **Security review** when the change touches the security-critical list (CC-12): run `/security-review` as well, and handle its findings the same way.
3. **The owner's review.** The owner reads the diff, not only the summary, and the review findings with their answers. They tick the checklist of section 14. A pull request Claude wrote gets the same reading as any other.
4. **Waivers** (a missing test, a skipped document) are written in the pull request with a reason, by the owner (Test Strategy TD-6).

### 4.7 Merge

- The owner merges, by **squash** (CD-3), only when every check is green, the reviews are done, the checklist is ticked and no conversation is unresolved. The squash commit's title is the pull request's title; check it before confirming.
- The branch is deleted after the merge.
- If `main` goes red, fixing it comes before any other merge. The `main-red` issue says which run failed (CC-10, `.github/workflows/main-red.yml`); it closes itself when `main` is green again.

### 4.8 After the merge

`release.yml` builds each image once, tags it `sha-<commit>`, smoke-tests those exact images and re-tags them `:main`. Nothing reaches production until the owner releases it:

- **Production runs only version tags** ([changelog](../CHANGELOG.md) CL-2, CL-7). A release is a pull request titled `chore(release): vX.Y.Z`. It first joins the entries waiting in `changelog.d/` into *Unreleased* (`python3 scripts/ci/changelog_fragments.py collect`, which deletes them), then moves *Unreleased* under the new version and adds the release notes. Before preparing it, check the open pull requests (`gh pr list`): let any that are about to merge land first, and merge the release before anything else. If one merges in between, update the release branch with `main` and collect again: the release pull request's CI fails while an entry is left, and the tag run warns about one. The number follows the changelog's "Versions" table. Its merge commit is tagged `vX.Y.Z`, and that version is deployed (deployment.md, "Release"). The tag can be pushed as soon as the release pull request merges: the tag run waits, up to 45 minutes, for `main`'s release run of the same commit to pass before it re-tags those images.
- The Test Strategy's gate comes first: no open S1 or S2 bug, the manual pass on a local stack, and then the read-only `@prod` run after the deploy (Test Strategy 9.3 to 9.5).
- **With automatic deploys on, merging the release pull request is the go-ahead** ([ADR-0032](adr/0032-deploy-on-merge-pulled-by-the-server.md)): `release.yml` tags the version once its images have passed, the server deploys it, checks the site and goes back if a check fails, and the *Deploy watch* run says when it is live. The pull request's *Changelog entry* check says beforehand what merging will do.
- **A release deploys by itself only if its entry says so**: `- **Deploys by itself.**` as the start of the first bullet under *Upgrade*. Write it only when nobody has to do anything before or after the deploy (no data script, no new line in `.env`, no database user, no new major version of MongoDB, Redis or Kafka), going back is safe, and the manual pass was done on a build of this pull request. Changed settings of Kong or Mosquitto are fine: `deploy.sh` restarts them. It belongs in the release pull request alone, never in `changelog.d/`.
- Every other release, and every release while automatic deploys are off, the owner deploys with `scripts/deploy/deploy.sh X.Y.Z` on the server (deployment.md, the run book; the release run's summary shows the command). On the shared server, never run `docker compose` with `-f` or a plain `docker compose pull` (CLAUDE.md, "Deployment"). Upstream images are pinned by digest in `docker-compose.yml`: keep them pinned.
- **Claude Code never deploys, and never merges a release pull request.** It may write one; the owner merges it.

### 4.9 Urgent fixes

An S1 (data loss, a security hole, the site down) goes through the same flow, but faster: a small `fix` pull request, CI green, and the owner's reading. The Claude review may then run right after the merge, and its findings become a follow-up pull request (CC-8). CI is never skipped. The fix's pull request may also carry its own release (moving *Unreleased* under the new version), so its merge commit can be tagged straight away (changelog CLD-5). Such a commit isn't titled as a release, so its tag is pushed by hand. Rolling back first (checking out the previous version's tag and setting `TECHLEARN_TAG` to it) is often quicker than a fix.

---

## 5. Python standards

### 5.1 Tools

| Tool | Settings | Status |
|---|---|---|
| ruff check | `ruff.toml` at the root, one version for everyone (`0.17.7`, as in CI). The rule groups: `E9`, `F`, `ASYNC`, `I` (import order; each service's folder is a source root, so its own modules sort as first-party), `UP` (pyupgrade), `B` (bugbear; FastAPI's `Depends()` and its other parameter functions are allowed in a default) and a chosen set of `S` (security) rules (CC-2). Each was added at zero findings. Fix a new finding, or ignore it on its own line with the reason: `# noqa: S603 - why this call is safe` | All in CI |
| ruff format | The defaults: 88 columns, double quotes. The one reformatting commit is in `.git-blame-ignore-revs` | In CI |
| pyright | Standard mode, its default; strict mode for the critical modules (Test Strategy section 5), whose first line is `# pyright: strict`. A baseline of today's errors, which may only shrink (CC-15) | In CI (CD-6) |
| Python version | The images' version, `python:3.15-slim`; each service's `requires-python` matches it, and so does `ruff.toml`'s `target-version` (`py315`) | |

**Strict mode** reports everything whose type isn't known: a parameter without a type, a bare `dict` or `list`, a value from a library without types. A critical module has no errors in it and none in the baseline, and CI fails if one of the files in `tests/coverage-critical.toml` lacks the first line. In such a file:

- A database is a `Database` and a stored document a `Document`, from `techlearn_common.mongo`; a Redis client is `redis.asyncio.Redis`; the caller is `tuple[str, str]`.
- For JSON and other data of unknown shape, `is_dict` and `is_list` from `techlearn_common.narrow` say what `isinstance` can't: that the items may be anything.
- A route's return type is part of the API (section 5.3). Don't add one only to please pyright.
- Where a library has no types, ignore the one rule on the one line and say why: `# pyright: ignore[reportUnknownMemberType]`, with a comment. No bare `# type: ignore`, and no `cast` to silence an error.

### 5.2 Style

- Type hints on every new or changed function's parameters and return value. Avoid `Any`; when it can't be avoided, say why in a comment.
- Names follow PEP 8: `snake_case` for functions and variables, `PascalCase` for classes and Pydantic models, `UPPER_CASE` for module constants.
- A module whose purpose isn't obvious starts with a docstring that says what it does and why (as `techlearn_common/events.py` does). Comments explain *why*, not *what*.
- Small functions with one job; return early instead of nesting.
- No wildcard imports, no mutable default arguments, no bare `except:`. Catch the narrowest exception that can happen, and log or re-raise it, never swallow it silently.

### 5.3 Routes and the API

- Every route is under `/api/v1/<prefix>` and is registered with `include_router` in `main.py`. **A new prefix also needs a route in `kong/kong.yml`, with all its HTTP methods in that route's `methods` list**; otherwise Kong answers 404 while the service itself works.
- **Typed request and response models.** Request bodies are Pydantic v2 models, with limits on the fields (lengths, ranges, patterns) instead of checks in the handler. Every new or changed route declares its response with `response_model` or a return type, so that its OpenAPI entry is generated from the code ([API README](api/README.md) A-1). When it does, its response entry in `docs/api/supplements/` is deleted (API-5).
- **Roles.** Each route gets the caller from `get_current_user` (`(user_id, role)`) and checks the role itself. An admin-only route calls `require_admin(role)`, which `utils/auth.py` takes from the shared package. The frontend's route guards are only for convenience: the service always checks.
- **Errors.** Use the status codes of [API README](api/README.md) section 5.1. Every error is a problem (`application/problem+json`, A-2): `raise Problem("invalid-transition", "A sentence for the reader.", current_status=...)` from `techlearn_common.problems` when a client can act on the kind of refusal, else an `HTTPException` with a readable `detail`, which gets the kind that fits its status. `detail` is never an object or a list. The site reads errors only through `src/utils/apiError.ts`. A response never contains an exception's text or a stack trace.
- **Identifiers, times and lists.** IDs are ObjectIds, sent as 24 hex digits; a malformed ID is a `404`. Times are timezone-aware UTC (`datetime.now(timezone.utc)`) and are sent as RFC 3339 with the offset. New lists use `page` and `per_page` and answer `{data, meta}` (A-6). Every list has a maximum page size.
- **Changes to the contract** follow the change policy ([API README](api/README.md) section 10): additions are fine; removals and renames need a deprecation, or `/api/v2`, once 1.0.0 is out. Every change goes in [docs/api/CHANGELOG.md](api/CHANGELOG.md).
- **New public routes** get a rate limit in `kong/kong.yml`.

### 5.4 Async code

- Never block the event loop (ruff's `ASYNC` rules catch the common cases). Slow or blocking library calls go to a thread with `asyncio.to_thread`: password hashing, Pillow, large file reads. Long jobs, such as video, go to Celery.
- Every network call has a timeout: the MongoDB client (already set in `db/mongodb.py`), the Redis clients (not set yet, CON-10), outbound HTTP (`httpx.AsyncClient(timeout=...)`), MQTT and SMTP.
- Background tasks started in the lifespan are kept in a list and cancelled on shutdown, as the shared producer (`techlearn_common.events`) does.

### 5.5 Configuration

- Settings come from `config.py` (pydantic-settings), never from `os.environ` elsewhere.
- A new variable goes, in the same pull request, into `.env.example` (with a comment and a placeholder), into each Compose file that needs it, and into deployment.md if production must set it.
- Secrets have no default value, so a missing one fails at startup instead of running with a weak value.

### 5.6 MongoDB

- One database, `techlearn`. Each collection has one owning service ([Data Schema](DATA_SCHEMA.md)). Writing to another service's collection needs a Data Schema entry and an ADR-0003 reason.
- **Schema changes are additive**, so that the previous release still runs after a rollback (CLAUDE.md, "Deployment"). A rename or removal takes two releases: first stop using the field, then remove it. A new collection, field, index or retention rule goes into the Data Schema in the same pull request (CD-8).
- Each service lists the indexes of its own collections in `db/indexes.py`, and creates them at startup with `techlearn_common.indexes`. A changed index gets a new name; a migration removes the old one.
- A reference to a user or tutorial is stored with `reference()` and looked up with `either_form()` (`techlearn_common.mongo`), except those Data Schema 3.2 lists as still text. An e-mail address from a request has the type `EmailAddress`, and an account is found with `find_by_email()` (`techlearn_common.emails`).
- A new or changed field also goes into its collection's schema, `techlearn_common/schemas.py` (Data Schema 3.5). Every API test ends by checking that what the service stored fits. A new collection also goes into its owner's list in `mongo/init/10-service-users.js`.
- **Startup code runs in every uvicorn worker.** Seeding and index creation must be safe when two workers race: `insert_many(ordered=False)`, ignoring only duplicate-key errors (code 11000), and a fixed `_id` for singletons, as the shop-svc and settings-svc seeders do.
- Every query that returns a list has a limit and, where it can, a projection. No unbounded `find()`.
- Personal data follows the Data Schema's retention and erasure rules (D-2, D-4). Don't copy personal data into a new collection without a Data Schema entry.

### 5.7 Kafka events

- **Publish only after the database write has succeeded**, with `kafka.producer.publish(topic, payload)`. It never raises: if Kafka can't take the event, it goes to the `event_outbox` collection and is sent later.
- Payloads are flat JSON. `publish` adds `event_id`, `occurred_at` and `schema_version`, and the message key: the entity's ID (A-3). A new kind of topic needs its key field in `techlearn_common.event_fields`.
- **Consumers must be idempotent.** Delivery is at least once: the outbox can send an event twice, and a rollback can replay older ones. The shared consumer drops repeats by `event_id`, but not after a crash or a dead letter, so a handler must still tolerate one. Accept the previous `schema_version`.
- A new topic goes into [events.asyncapi.yaml](api/events.asyncapi.yaml) in the same pull request. If it needs its own settings (for example a short retention because it carries a secret), it also goes into `ENSURE_TOPICS` in the producer.
- Events never carry passwords or tokens. E-mail events carry codes and invitation links only because they must, with short retention (DATA-22).

### 5.8 Code the services share

The shared package `libs/techlearn-common` ([ADR-0028](adr/0028-shared-python-package.md), roadmap P1-4) holds what the services used to copy from each other. The token check, the MongoDB connection, the Kafka producer and consumer, logging, the security headers and the health endpoint are there: a service's `utils/auth.py` only configures the check with the public keys (ADR-0029), `db/mongodb.py` the connection with its address and database name, `kafka/producer.py` the producer with the service's topics (`ENSURE_TOPICS`), `kafka/consumer.py` the consumer with its topics and handler, and `main.py` calls `configure_logging` and adds `SecurityHeadersMiddleware` and, with `add_health`, a check for each database the service needs. Every service runs the package's tests through those files in CI (`TL_IMPL=service`). A change to the package reaches every service, so run every service's tests; a new dependency goes into the extra that needs it (`auth`, `kafka`, `mongo`) and into every service's lock (`uv lock` in each folder).

Before copying a helper from one service to another, move it into the package. The few lines of `db/redis.py` are still each service's own, and differ on purpose: tutorial-svc has two instances, shop-svc gives up on a slow cache. **A fix to one copy goes into every copy in the same pull request.**

### 5.9 Logging

- **structlog, with one JSON object per line on stdout, in every service.** `configure_logging()` from the shared package (`techlearn_common.logs`) sets it up in `main.py` and, for asset-svc's worker and beat, in `celery_app.py`. The lines of uvicorn, Celery and the libraries come out in the same format. In a module: `log = structlog.get_logger()`. **Never `print()`.**
- Every line has `timestamp` (UTC), `level`, `logger` and `event`, then its own fields; a traceback is in `exception`. A request is `{"event": "http_request", "method": "GET", "status": 200, "path": "/api/v1/tracks"}`, a WebSocket `{"event": "websocket", ...}`, both without the query string and the client's address.
- `info` is the lowest level written: `debug` lines appear nowhere.
- The first argument is an event name in `snake_case` (`kafka_event_queued`); details go in key-value fields (`topic=...`, `tutorial_id=...`), not into the message text.
- Levels:
  - `debug`: development detail only.
  - `info`: a state change worth knowing (a tutorial published, a worker started).
  - `warning`: a problem that was handled (Kafka down, the event queued).
  - `error`: an operation failed and someone should look.
  - `exception`: as `error`, with the traceback, for the unexpected.
- **Never log** passwords, tokens of any kind (access, refresh, invitation, reset, socket), one-time codes, keys or secrets, `Authorization` or `Cookie` headers, the bodies of sign-in, registration or reset requests, or e-mail contents.
- As a safety net, the shared configuration writes `[redacted]` for fields such as `password`, `token` and `otp` and for the user and password in an address, and `[e-mail]` for an e-mail address in any text. Don't rely on it: names and one-time codes inside a message pass through.
- Log user IDs, not e-mail addresses or names: they are personal data (Security SD-4). IP addresses appear only in the security events of Security section 9.

### 5.10 Secure coding

The Security and Threat Model holds the threats; these are the rules that keep code clear of the common ones:

- Check access on the server for every route and WebSocket. Never trust a role, user ID or price sent by the browser.
- Uploads are checked by their content, not their name, and within the size limits (asset-svc).
- User-written HTML and Markdown are shown only through the sanitising renderer or the sandboxed embed (section 6.7).
- Outbound connections to addresses that users give (MQTT brokers, simulation sites) are refused for private, loopback and Docker-network addresses (Security SC-11), or limited to an allow-list (SD-7).
- Compare secrets with `hmac.compare_digest`. Make random values with `secrets`, never `random`.
- No `eval`, `exec`, `pickle` of untrusted data, `yaml.load` without `SafeLoader`, `subprocess` with `shell=True`, or `verify=False`. ruff's security rules catch all of these but `exec` (section 5.1).

---

## 6. Frontend standards

### 6.1 Tools

| Tool | Settings | Status |
|---|---|---|
| `vue-tsc` | `strict`, `noUnusedLocals`, `noUnusedParameters` (`tsconfig.json`). A blocking gate | In CI |
| ESLint | A flat config (`eslint.config.mjs`): `eslint-plugin-vue`'s essential rules, `typescript-eslint`'s recommended ones, and `eslint-config-prettier` last, so that the two don't disagree (CC-4). Of the rules it turns off, only `no-unexpected-multiline` finds mistakes rather than layout; it stays on, as the code has no semicolons | In CI |
| Prettier | `.prettierrc`: `semi: false`, `singleQuote: true`, `printWidth: 100`, `arrowParens: avoid`, two-space indent: the style most files already used (777 single-quoted imports, none double-quoted; almost no semicolons; more `x =>` than `(x) =>`, so `avoid` made the reformat 844 lines smaller) (CC-3). Every other option keeps Prettier's default: each alternative made the reformat larger, or smaller by under ten lines. `.prettierignore` leaves out generated files, `public/` (served as written) and Markdown. The version is pinned exactly, in `package.json` and the pre-commit hook, and Dependabot leaves it alone: change both by hand, then run `npm run format` | In CI, and pre-commit |
| Vitest | Unit tests (Test Strategy 4.2), settings in `vitest.config.mts` | In CI |

### 6.2 Vue and TypeScript

- Components use `<script setup lang="ts">` and the Composition API. Props and emits are typed: `defineProps<{...}>()` and `defineEmits<{...}>()`.
- No `any`: use `unknown` and narrow it, or write the type. Shared types live in `src/types/`; form schemas (zod) in `src/schemas/`.
- Import with the `@/` alias, never long `../../` paths.
- An event handler with more than one statement is an arrow function, `@click="() => { a = 1; b = 2 }"`, or a function in `<script setup>`. Prettier writes no semicolons, and Vue's compiler reads a handler as statements only when it contains one, so `@click="a = 1; b = 2"` stops compiling once Prettier has laid it out. Only `vite build` notices: `vue-tsc` and ESLint accept it.
- Components are named in `PascalCase` (`ViewerPoll.vue`), composables `useThing.ts`, stores `useThingStore` in `src/stores/`.
- **API calls go only through `useApi()`** (`composables/useApi.ts`), which adds the token and refreshes it once on a 401. No direct `fetch` or new axios instances.
- The access token lives only in memory, in the auth store. Personal data isn't stored in `localStorage`, except what the Data Schema allows: reading progress on the device (D-12), and the visitor ID once the reader consents (D-10, Security SD-13).

### 6.3 Pages and routing

- Routes come from the files in `src/pages/` (unplugin-vue-router). Access rules go in the page's `<route lang="json">` block, e.g. `{ "meta": { "requiresAuth": true, "roles": ["admin"] } }`. These rules only shape the interface; the service checks access itself.
- `src/typed-router.d.ts` is generated; commit it with the page that changes it.
- Each page handles its loading, empty and error states, and "not found" and "no access" ([App Flow Document](APD.md)).

### 6.4 Components and styling

- **Vuetify is the only component library** ([ADR-0025](adr/0025-vuetify-only-component-library.md)). PrimeVue and PrimeIcons are gone (P2-3), and `src/test/libraries.spec.ts` keeps them out. Short messages go through `useToast`, questions before something that can't be undone through `useConfirm`. Tailwind is for layout utilities.
- **Colours, radius, fonts and spacing come from the Mainline tokens** ([Design Brief](DESIGN_BRIEF.md)). New and changed code has no hex or `rgb()` values and no Tailwind stock colour classes such as `text-gray-400`. A screen moves to the tokens when it is next changed, and new screens start on them (DD-7). With tokens, dark mode works without extra code (DD-5).
- Icons come from the bundled Material Symbols set; fonts are self-hosted (DD-4). **Nothing is loaded at runtime from a CDN**: scripts, fonts and icons are bundled (Security TH-13 to TH-16).
- Keep components small. A component over about 500 lines, or with several jobs, is split as it is changed (roadmap P2-4).

### 6.5 Accessibility

TechLearn aims at WCAG 2.1 AA (PRD PLT-3):

- Everything works with a keyboard, focus is always visible, and dialogs trap focus and return it when they close.
- Inputs have labels, images have alt text (or `alt=""` when decorative), and icon-only buttons have an `aria-label`.
- Text meets the contrast of the Design Brief; colours chosen by authors go through the contrast checker.
- Motion respects `prefers-reduced-motion`.
- axe runs in the end-to-end tests, and a new serious or critical problem fails the pull request (Test Strategy TD-3).

### 6.6 Interface text

British English, in the public voice the Design Brief sets (DD-1, DC-15). Use its wording: "Sign in", "Sign up", "Sign out"; never "Login" or "Register". Only real figures are shown; no made-up numbers.

### 6.7 User content

- Markdown is rendered only through the sanitising renderer: `marked` and DOMPurify, bundled. If sanitising fails, the text is shown as plain text (Security SC-3). The renderer is `frontend/src/utils/markdown.ts`. Mermaid runs with `securityLevel: 'strict'`.
- `v-html` is used only on sanitised output, never on raw text from a user or the API.
- HTML embeds run in the sandboxed frame with no network access (SD-3). Simulation blocks accept only allow-listed sites (SD-7).

---

## 7. Adding a block type

Missing a step means the block is rejected on save (422), not found in search, or broken in dark mode. The steps:

1. `src/types/blocks/index.ts`: the props interface. **All props are optional**, and viewers must handle `undefined`.
2. `src/types/tutorial.ts`: `Block<'my_block', MyBlockProps>`, added to the `AnyBlock` union.
3. `components/viewer/blocks/ViewerMyBlock.vue`, and a branch in `components/viewer/ViewerBlock.vue`.
4. `components/builder/blocks/BuilderMyBlock.vue`, and a branch and an icon in `components/builder/BuilderBlock.vue`.
5. `components/builder/panels/DrawerPanelMyBlock.vue`, and a branch and its `TYPE_LABEL` in `components/builder/BlockDrawer.vue`. **The panel has two tabs, Component and Container.** Copy the Container helpers from an existing panel, and use `shared/ColorAlphaPicker.vue` for colours, which offers the theme's colours first.
6. `components/builder/BuilderPalette.vue`: default props and default grid size.
7. `KNOWN_BLOCK_TYPES` in `services/tutorial-svc/models/page_tree.py`.
8. If the block holds searchable text: `TEXT_BEARING_PROPS` in `services/search-svc/kafka/extract.py`.
9. Styling with the tokens only, including dark values for any colour it sets; text in the block passes the contrast check (Design Brief).
10. Keyboard and screen-reader use in both the viewer and the builder (section 6.5).
11. If it changes an existing block's props: a migration in `utils/blockMigrations.ts` and a higher `schema_version`, so that old page trees still open.
12. If it shows live data: its broker and topic are added to the list readers may see when the tutorial is published (Security SD-2).
13. The block contract test passes. It builds a page tree with one block of every palette type and checks that tutorial-svc accepts it (Test Strategy 4.3; roadmap P1-1).
14. Documents: the page-tree section of the [Data Schema](DATA_SCHEMA.md), and the block's default look in the [Design Brief](DESIGN_BRIEF.md) (CD-8).

---

## 8. Tests in every pull request

The [Test Strategy](TEST_STRATEGY.md) sets what is tested and how; these are the rules for a single pull request (TD-6):

- **A bug fix** includes a test that fails without the fix.
- **A new or changed feature** includes unit or API tests for its rules, and a Playwright journey once its PRD requirement is live.
- **A critical module** (Test Strategy section 5) keeps at least 90% branch coverage. A pull request that adds a module of that kind adds it to the list.
- **A waiver**, for example for a change to wording only, is written in the pull request with its reason (section 4.6).
- Tests go in `services/<name>/tests/unit/` and `tests/api/`, the shared ones in `tests/`, and frontend tests next to their code as `*.spec.ts` (Test Strategy 4.1, 4.2).
- Tests are deterministic: no real network, no fixed sleeps, no dependence on the order they run in. A flaky test gets a `flaky` issue (Test Strategy 8.3).

---

## 9. Documentation in every pull request

Each document says what it describes. A pull request that changes one of these things updates the document in the same pull request (CD-8):

| If the pull request changes | Update |
|---|---|
| Anything a reader, author, editor, admin, operator or developer would notice | Its changelog entry, `changelog.d/<branch>.md` (section 4.4) |
| An endpoint, request, response, role or rate limit | The OpenAPI files: `scripts/api/build-all.sh`, the supplement if needed, and [api/CHANGELOG.md](api/CHANGELOG.md) |
| A Kafka topic, event, Redis channel or WebSocket message | [api/events.asyncapi.yaml](api/events.asyncapi.yaml) and [api/CHANGELOG.md](api/CHANGELOG.md) |
| A collection, field, index, validator or retention rule | [DATA_SCHEMA.md](DATA_SCHEMA.md) |
| A page, navigation, journey or screen state | [APD.md](APD.md) |
| Tokens, components, block looks or interface wording | [DESIGN_BRIEF.md](DESIGN_BRIEF.md) |
| Sign-in, access rules, secrets, uploads, embeds, or anything reachable from outside | SECURITY.md: the threat's status, or a new threat |
| Compose files, environment variables, ports, deploy or backup steps | deployment.md and INFRASTRUCTURE.md |
| An architectural choice | A new ADR in `docs/adr/` ([README](adr/README.md)) and the TAD |
| Test levels, tools, critical modules or journeys | [TEST_STRATEGY.md](TEST_STRATEGY.md) |
| Behaviour a test case describes, or a PRD requirement's status | The case in [testing/cases/](testing/cases/): its steps, expected result, *Run* and *Today* |
| A PRD or TRD requirement, a test case, a test that carries a case ID, or where a requirement is built or which roadmap item changes it | [RTM.md](RTM.md): run `python scripts/docs/rtm.py`, and update the row's Built in and Work cells by hand |
| How to install, run or check the stack, or a port | The [root README](../README.md) and [CLAUDE.md](../CLAUDE.md) |
| A service's purpose, routes, collections, Redis keys, events or special needs | That service's `README.md` |
| A Redis key, channel or command that a service didn't use | `redis/redis.users` or `redis/redis-cache.users`, and [DATA_SCHEMA.md](DATA_SCHEMA.md), section 7 |
| The frontend's structure, stores, routing or builder | [frontend/README.md](../frontend/README.md) |
| Commands, architecture or rules that every session needs | [CLAUDE.md](../CLAUDE.md), and this guide |
| A finding in any document | That finding's status: "Fixed YYYY-MM-DD by #PR" |

The roadmap isn't edited per pull request: issues close with their pull requests, and the roadmap is brought up to date at the monthly review (RD-3). A document that describes the code names the commit it describes; a pull request that brings it up to date changes that commit too.

Documents are written in plain British English, for the reader the index names.

---

## 10. Secrets

**Never in git:**

- `.env` and any other environment file with real values. `.env.example` holds placeholders only.
- Keys (the signing keys, `FERNET_KEY`, SSH and age keys), passwords, API tokens, certificates and their private keys.
- Backups, database dumps, and production data of any kind, including personal data in test fixtures. Test data is made up.

**Rules:**

- gitleaks scans every pull request in CI, and on each commit once pre-commit is set up. Examples in documents use obvious placeholders (`<token>`), because a realistic-looking example fails the scan (PR #15).
- A false positive goes into `.gitleaksignore`, with the reason, only after the owner agrees.
- **If a secret is committed, it is leaked**, even if the commit is removed. Rotate it first (Infrastructure Plan, secrets table), then remove it.
- Secrets reach containers from the server's `.env`, and the Ed25519 private key as a mounted file (Security SC-12). They are never built into an image (SD-6). The master copy of every production secret is the owner's password manager (Infrastructure ID-6).
- Production secrets and personal data are never pasted into Claude Code or any other AI tool.

---

## 11. Dependencies

### 11.1 Before adding one

- Is it needed? Prefer the standard library, or a dependency already in use.
- **Licence (CD-4):**

| Licence | In the product (images, browser bundle) | In tools that aren't shipped (CI, tests, scripts) |
|---|---|---|
| MIT, BSD, Apache 2.0, ISC, Python Software Foundation, SIL OFL (fonts), CC0 | Yes | Yes |
| MPL 2.0 | Yes, unmodified | Yes |
| LGPL | Ask the owner | Yes |
| GPL, AGPL | No | Yes (e.g. k6) |
| Commercial, paid, "free for non-commercial use", or needing a licence key | Only with the owner's approval first | Only with the owner's approval first |

- It is maintained: a release in the last year, and issues that get answers.
- For the frontend, its size in the bundle is acceptable. It is bundled, never loaded from a CDN.
- The pull request says what it is for, its licence and its cost.

### 11.2 Python

Each service lists its direct dependencies in `pyproject.toml`, and `uv.lock` pins everything (ADR-0022). After changing the list, run `uv lock` in the service's folder and commit both files. CI installs with `uv sync --frozen`, so a stale lock file fails.

### 11.3 Frontend

`npm` with `package-lock.json`; CI installs with `npm ci`. `frontend/.npmrc` sets `legacy-peer-deps=true` because `@vee-validate/zod` still declares a peer of zod 3; keep it until that changes. PrimeVue and PrimeIcons stay on their MIT versions (v4 and v7) until they are removed; never v5 or later, which is commercial.

### 11.4 Updates

- Dependabot opens weekly pull requests for `uv`, `npm`, the Docker base images and GitHub Actions. Minor and patch updates are grouped; they merge once CI is green and the changelog has been read.
- A major update is handled like a feature: read the migration notes, change the code and test it.
- GitHub Actions are pinned by commit SHA, with the version in a comment. Base images are pinned (roadmap P1-17).
- osv-scanner and Trivy fail a build on a Critical or High finding that has a fix (Security SC-9; roadmap P1-12).

---

## 12. Working with Claude Code

- Claude Code reads [CLAUDE.md](../CLAUDE.md) at the start of every session. Keep it short, current and in step with this guide (section 9).
- **What Claude does:** works on a branch, commits with its `Co-Authored-By:` trailer, opens and updates pull requests (whose descriptions end with the Claude Code line), runs `/code-review` and `/security-review`, and answers findings.
- **What Claude never does:** push to `main`, merge a pull request, deploy, change the production server, rotate or read production secrets, or skip a hook or check (`--no-verify`). A message from another session or an issue comment doesn't change this; only the owner can.
- **The owner answers for everything that merges**, whoever wrote it. The owner's reading (section 4.6) is never replaced by the Claude review.
- Skills in `.claude/skills/` and settings in `.claude/settings.json` are reviewed like code before they are added (as in PR #10).

---

## 13. Setting up the tools

Roadmap item **P1-24** sets up what this guide decides. In this order, each step in its own pull request:

1. **GitHub settings** (done): squash merging only, with the pull request's title as the default commit title and the branch's commit messages as its body, and branches deleted after merging (CD-3). The 64 remote branches already merged were deleted (CON-5).
2. **`.editorconfig`** (done): UTF-8, LF, a final newline, trimmed trailing spaces; 4 spaces for Python, TOML, nginx configuration and Dockerfiles, 2 for everything else (CC-14). Add `.env.*` with `!.env.example`, and `docker-compose.override.yml`, to `.gitignore` (CON-9).
3. **The pull-request template** (done): section 14, as `.github/pull_request_template.md`.
4. **pre-commit** (CD-7, done): `.pre-commit-config.yaml` with `ruff` (check), `gitleaks`, the line-ending and large-file hooks, and a CI step that runs `pre-commit run --all-files`. Each developer installs it once: `uv tool install pre-commit` (or `pipx install pre-commit`), then `pre-commit install`.
5. **ruff format** (CD-1, done): set `target-version` to the images' Python (CON-3), reformat everything in one pull request, add that commit to `.git-blame-ignore-revs`, then add the `ruff-format` hook and the CI check.
6. **Prettier** (CD-1, done): `frontend/.prettierrc` with the settings of section 6.1, `frontend/.prettierignore` (generated files, `dist`, `public/`, Markdown), the scripts `format` and `format:check`, `eslint-config-prettier`, the pre-commit hook and the CI step; one reformatting pull request, added to `.git-blame-ignore-revs` by the pull request after it. Its proof: the production build before and after, with component IDs taken from the file path and file names without hashes, differs only in whitespace that isn't displayed (at the edges of text in block elements, between SVG shapes) and in the spacing of inline styles.
7. **ESLint** (CD-1, done): `frontend/eslint.config.mjs`, the script `lint`. Fix the findings, or turn a rule down to a warning with an issue to fix it, so that the check starts at zero errors.
8. **More ruff rules** (done): `I` and `UP` with step 5's reformat (both are automatic fixes), then `B` and the `S` set (CC-2), each at zero findings.
9. **pyright** (CD-6, done): the baseline of today's errors (`tests/pyright-baseline.json`, checked by `scripts/ci/pyright_gate.py`, as pyright has no baseline of its own) and a CI step in each service's job and the shared package's. Standard mode is pyright's default and each critical module asks for strict mode itself, so there is no configuration file (CC-15).
10. **CI extras** (done): the title check (CC-11, with the changelog check) and the `main-red` report (CC-10).
11. **CLAUDE.md** (done, with each step): its "Checks" section lists the new commands.

The reformatting pull requests are the only ones allowed to change thousands of lines; merge them when no other branch is open, to avoid conflicts.

---

## 14. Pull-request template and review checklist

The template, to be saved as `.github/pull_request_template.md`:

```markdown
## What and why

<!-- What changes, and why it's needed. Link the issue: Fixes #123 -->

## How it was tested

<!-- The tests added or changed; what was run by hand, if anything. -->

## Documents updated

<!-- Which documents in docs/ changed (section 9 of CONTRIBUTING.md), or "none needed". -->

## Checklist

- [ ] The title follows the commit convention, with `!` if it breaks the API or an event
- [ ] Tests cover the change, or a waiver is written above with its reason
- [ ] The documents this change makes stale are updated; fixed findings are marked
- [ ] `changelog.d/<branch>.md` lists this change, or the pull request is labelled `no-changelog`
- [ ] No secrets, keys, personal data or production data in the diff
- [ ] New dependencies: licence and cost named, and allowed by CD-4
- [ ] Database changes are additive; the previous release still runs
- [ ] New API prefix: Kong route and methods added. New public route: rate limit
- [ ] Events are published after the database write; consumers tolerate repeats
- [ ] Code copied into every service is changed in every copy
- [ ] Interface: tokens only (no hex, no stock colour classes), keyboard and screen reader checked, British English
- [ ] `/code-review` run and its findings answered
- [ ] `/security-review` run, if the change touches the security-critical list
```

**What the owner looks for**, beyond the checklist:

- **Correctness:** does it do what the issue asks, including the edge cases (empty, missing, too long, two at once)?
- **Access:** can any role reach something it shouldn't? Is every new route checked on the server?
- **Data:** is anything lost, duplicated or kept longer than the Data Schema allows? Does a rollback still work?
- **Failures:** what happens when MongoDB, Redis, Kafka or a broker is slow or down? Are errors logged once, without secrets?
- **Tests:** would they fail if the code were wrong?
- **Readability:** clear names, small functions, comments that explain why.
- **Scope:** nothing unrelated, no leftover debugging, no commented-out code.

---

## 15. Findings

| ID | Severity | Status | Finding | Effect | Fix |
|---|---|---|---|---|---|
| CON-1 | Low | Mitigated (CD-2) | `main` is protected since 2026-12-22, but an admin can still override it, and the required checks are listed by name | An override, or a renamed check that no longer matches, lets a merge through or blocks every pull request | The rules of section 4, the `main-red` report (CC-10), and the note in CD-2 on services |
| CON-2 | Medium | Fixed (P1-24 steps 5 to 7) | No formatter for Python or the frontend (the frontend linter, ESLint, is in) | Style varies from file to file; reviews spend time on layout | P1-24, steps 5 to 7 |
| CON-3 | Low | Fixed (P1-24 step 5) | `ruff.toml` set `target-version = "py311"`; every image runs Python 3.15 | Once the `UP` rules are on, ruff suggests 3.11-era code and misses newer syntax | Set it to the images' version (P1-24, step 5) |
| CON-4 | Medium | Fixed 2026-12-22 | Only auth-svc, user-svc and asset-svc (`utils/logging_config.py`, for the API and Celery) logged JSON with structlog. tutorial-svc, settings-svc, search-svc, mqtt-svc, notif-svc and shop-svc used the standard library's logging as plain text | Logs couldn't be searched or parsed in one way; the TAD's description ("most services log JSON") is wrong | Done: one configuration in the shared package (`techlearn_common.logs`, P1-4), in every service (section 5.9) |
| CON-5 | Low | Fixed (P1-24 step 1) | The repository allows merge commits, squash and rebase, and keeps merged branches (22 remote branches today, 12 of them already merged) | Mixed history on `main`; stale branches | P1-24, step 1 |
| CON-6 | Low | Fixed (P1-24 steps 2 to 4) | No pull-request template, `.editorconfig` or pre-commit configuration. All three are added | The checklist depends on memory | P1-24, steps 2 to 4 |
| CON-7 | Low | Open | 93 of the 127 operations declare no response model (API-5) | Their OpenAPI shapes are hand-written in the supplements | Section 5.3: new and changed routes declare it; the rest as they are touched |
| CON-8 | Low | Open | The root holds files the app doesn't use (`run.py`, `HOW TO RUN.txt`, `requirements.txt`, `Docker cmds`) | New contributors may follow them | Delete them in a `chore` pull request (roadmap label `cleanup`) |
| CON-9 | Low | Fixed | `.gitignore` covers `.env` and `*.env.local`, but not other variants such as `.env.production`, nor a local `docker-compose.override.yml` | Such a file could be committed by mistake; gitleaks would catch most secrets in it, but not all | Add `.env.*`, `!.env.example` and `docker-compose.override.yml` (P1-24, step 2) |
| CON-10 | Low | Open | The Redis clients in all six services that use Redis (`db/redis.py`, and asset-svc's Celery task) set no socket or connect timeouts | A Redis that hangs instead of refusing holds requests open: sign-in, rate limits, the token blocklist, live data | `socket_timeout` and `socket_connect_timeout` on every client, in the shared package (P1-4) |

---

## 16. Follow-ups for other documents

| Document | Change | Owner |
|---|---|---|
| Roadmap | New item P1-24 "Contribution tooling" (done with this guide) | This guide |
| [Test Strategy](TEST_STRATEGY.md) 9.1 | The merge gate names the new checks (done with this guide) | This guide |
| TAD section 13 (observability) | "Most services log JSON with structlog" → every service logs JSON with structlog, set up by the shared package (CON-4, fixed 2026-12-22). No Redis client sets timeouts (CON-10) | The TAD session, if the owner asks |
| [CLAUDE.md](../CLAUDE.md) | Point to this guide; list the new commands in "Checks" when P1-24 adds them | P1-24, step 11 |
| DOCUMENTATION_INDEX.md row 12 | Exists (done with this guide) | This guide |

---

## 17. Defaults chosen while writing

| ID | Default |
|---|---|
| CC-1 | The guide lives in `docs/CONTRIBUTING.md`, like the other documents; GitHub shows it from `docs/` as well as from the root |
| CC-2 | The order of new ruff rule groups: `I`, `UP`, `B`, then from `S`: hard-coded passwords and temp files (`S105` to `S108`), `pickle` (`S301`), `eval` (`S307`), weak hashes (`S324`), `verify=False` (`S501`), unsafe `yaml.load` (`S506`), shell calls (`S602` to `S605`). Each pull request fixes its findings, or ignores one line at a time with a reason. Amended when the `S` rules were added: test files are exempt from `S105`, `S106` and `S603`, and the two scripts that create the smoke-test stack's users and sign in as them from `S105` (the per-file ignores in `ruff.toml`). Tests make up the passwords of the accounts they create and start the program under test, so the same comment on each of those lines would tell a reader nothing |
| CC-3 | Prettier settings follow the style most files already have, to make the one reformat as small as possible: no semicolons, single quotes, 100 columns |
| CC-4 | ESLint starts without type-aware rules, which are slow; it can add them later. `eslint-config-prettier` turns off the rules Prettier owns |
| CC-5 | Branch names are `<type>/<topic>`, with the commit types |
| CC-6 | Commit types and scopes as in section 4.3 |
| CC-7 | About 400 changed lines per pull request as a guide, not counting generated files, lock files and reformatting |
| CC-8 | Urgent S1 fixes may be merged before the Claude review, which then runs straight after (section 4.9) |
| CC-9 | pre-commit is installed with `uv tool install pre-commit` (or `pipx`), so it doesn't depend on a service's environment |
| CC-10 | The `main-red` report: a job that runs when a workflow on `main` fails and opens (or updates) one issue labelled `main-red`, using the built-in `GITHUB_TOKEN`. Free |
| CC-11 | The pull-request title check is a short script (`scripts/ci/pr_checks.py`, a regular expression) rather than a third-party action. It runs in its own workflow, `pr-checks.yml`, because `ci.yml` doesn't run when a title is edited, and a rerun there would cancel the full CI run |
| CC-12 | The security-critical list for `/security-review`: `services/auth-svc/`; `utils/auth.py` in any service; `tutorial-svc/utils/access.py` and `routers/publishing.py`; `tutorial-svc/websockets/`; asset-svc's upload, storage and transcoding code; `services/mqtt-svc/`; the frontend's Markdown, HTML-embed and simulation viewers, `stores/auth.ts`, `composables/useApi.ts` and the router guard; `kong/`, `nginx/`, `docker-compose*.yml`, `mongo/init/`, `mosquitto/`; `.github/workflows/`, `scripts/backup/`, `.gitleaksignore`; and any new dependency that ships in the product |
| CC-13 | Log levels and field names as in section 5.9 |
| CC-14 | `.editorconfig`: UTF-8, LF, final newline, trailing spaces trimmed (not in Markdown), 4 spaces for Python, TOML, nginx configuration and Dockerfiles (as those files are written today), 2 for everything else |
| CC-15 | pyright itself, run with `npx` in each service's folder with that service's `.venv`, not the fork basedpyright chosen first (amended when it was set up): a short script, `scripts/ci/pyright_gate.py`, does the baseline. There is no configuration file. A critical module turns on strict mode in its first line, `# pyright: strict`, not through a list of paths in a file: Pylance reads the comment whichever folder is open, and it stays with the module when that moves. The script checks that every file in `tests/coverage-critical.toml` has it |

---

## 18. Coverage of the index's requirements

| The index asks for | Where |
|---|---|
| Python and TypeScript/Vue style rules and the tools that enforce them | Sections 5.1, 5.2, 6.1, 6.2; decisions CD-1, CD-6, CD-7 |
| Repository layout | Section 3 |
| Branching and PR flow: branch, PR to `main`, required checks green, merge publishes images, deploy by hand | Section 4 |
| Typed Pydantic request and response models; routes under `/api/v1`; a Kong route for every new prefix | Section 5.3 |
| Kafka events after the database write | Section 5.7 |
| Race-safe startup code | Section 5.6 |
| structlog, never `print`; never log secrets, OTPs or tokens | Section 5.9 |
| Optional block props; the two-tab drawer panel; the full checklist for adding a block type | Section 7 |
| LF line endings | Section 3 ("Line endings"); section 13 (`.editorconfig`, the pre-commit hook) |
| Pull-request template and review checklist; tests required per PR | Sections 14 and 8 |
| Secrets and dependencies: what never goes in git | Sections 10 and 11 |
