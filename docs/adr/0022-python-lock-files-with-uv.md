# ADR-0022: Lock Python dependencies with uv

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built 2026-12-16 ([PR #16](https://github.com/tajay59/techlearn/pull/16)) |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD DEP-1, DEP-2, DEP-5 |
| **Related** | [ADR-0018](0018-build-once-promote-by-tag.md). `services/*/requirements.txt`, `services/*/Dockerfile`, `.github/dependabot.yml`, `.github/workflows/ci.yml` |

## Context

Each of the nine services lists its packages in an unpinned `requirements.txt`. Two builds of the same commit can install different versions, so a rebuild can break, and a security update arrives only by accident. Dependabot can't propose Python updates without a lock file. TRD DEP-2 requires a lock file per service and left the tool to an ADR: uv or pip-tools.

Some services' Dockerfiles install from a local `wheels/` folder first (`--find-links`), a workaround for slow downloads.

## Options considered

1. **uv.** `uv lock` writes a cross-platform lock file; `uv sync --frozen` installs exactly it. Very fast; also manages Python versions and virtual environments. Dependabot supports it.
2. **pip-tools.** `pip-compile requirements.in` writes a pinned `requirements.txt` with hashes. The smallest change to today's Dockerfiles; Dependabot's pip support handles it.
3. **Poetry.** Lock files and packaging; heavier than either for applications that aren't published as packages.

## Decision

uv, decided by the product owner on 2026-12-15:

- Each service gets a `pyproject.toml` listing its direct dependencies (with `requires-python` matching the images' Python, 3.15) and a `uv.lock`, both committed.
- Images copy a pinned uv binary from its official image and install with `uv sync --frozen --no-dev`. CI installs the same way, so CI and images use identical versions.
- `.github/dependabot.yml` gets a `uv` entry for each service folder.
- The `wheels/` mechanism is removed unless a slow network still needs it.

## Consequences

- Rebuilds are reproducible, and Python updates arrive as reviewable pull requests.
- Developers need uv to change dependencies (`uv add`, `uv lock`); running services still needs only Docker.
- Nine lock files to keep current; Dependabot's grouping keeps the pull requests manageable.
- A package without Python 3.15 support holds back its updates until it has it (TRD DEP-1 risk).
