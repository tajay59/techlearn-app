#!/usr/bin/env python3
"""Pull-request checks that need no service: the title and the changelog.

    python3 scripts/ci/pr_checks.py title       # PR_TITLE
    python3 scripts/ci/pr_checks.py changelog   # PR_TITLE, PR_LABELS (JSON list), PR_AUTHOR, CHANGED_FILES

Both read the pull request from environment variables, never from the command
line, so that a title can't be read as shell. They print why they fail and exit 1.
Rules: CONTRIBUTING sections 4.3 (CC-11) and 4.4 (changelog CL-6).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

TYPES = (
    "feat",
    "fix",
    "docs",
    "test",
    "refactor",
    "perf",
    "build",
    "ci",
    "chore",
    "revert",
)
SUMMARY_MAX = 72

TITLE_RE = re.compile(
    r"^(?P<type>[a-z]+)"
    r"(?:\((?P<scope>[a-z0-9][a-z0-9._/-]*)\))?"
    r"(?P<breaking>!)?"
    r": (?P<summary>\S.*)$"
)

# Dependabot writes its own titles and changelog lines are added for it in the
# release pull request (CL-6), so both checks pass its pull requests.
BOTS = {"dependabot[bot]", "app/dependabot"}
SKIP_LABEL = "no-changelog"
FRAGMENT_DIR = "changelog.d/"
RELEASE_RE = re.compile(r"^chore\(release\)!?: ")


def title_problems(title: str) -> list[str]:
    """Why a title doesn't follow the commit convention; empty when it does."""
    m = TITLE_RE.match(title)
    if not m:
        return [
            "The title must look like `<type>(<scope>): <summary>`, "
            "e.g. `fix(data): keep shared upload files`; the scope is optional."
        ]
    problems = []
    if m["type"] not in TYPES:
        problems.append(f"`{m['type']}` isn't a type. Use one of: {', '.join(TYPES)}.")
    summary = m["summary"]
    if summary != summary.rstrip():
        problems.append("The summary ends with a space.")
    if summary.rstrip().endswith("."):
        problems.append("The summary ends with a full stop; leave it out.")
    if len(summary) > SUMMARY_MAX:
        problems.append(
            f"The summary is {len(summary)} characters; keep it to {SUMMARY_MAX}."
        )
    return problems


def needs_changelog(files: list[str]) -> bool:
    """Whether a change to these files must be listed in CHANGELOG.md.
    Documentation alone (Markdown anywhere, or anything under docs/) needn't."""
    for f in files:
        if not f:
            continue
        if f.startswith("docs/") or f.endswith(".md"):
            continue
        return True
    return False


def is_fragment(f: str) -> bool:
    return (
        f.startswith(FRAGMENT_DIR)
        and f.endswith(".md")
        and f != FRAGMENT_DIR + "README.md"
    )


def changelog_problems(files: list[str], labels: list[str], author: str) -> list[str]:
    if author in BOTS or SKIP_LABEL in labels:
        return []
    if (
        "CHANGELOG.md" in files
        or any(is_fragment(f) for f in files)
        or not needs_changelog(files)
    ):
        return []
    return [
        "This pull request changes more than documentation but adds no changelog entry. "
        "Add `changelog.d/<branch name, / as ->.md` with the change under its heading "
        "(CONTRIBUTING 4.4), or, if no reader would notice it, label the pull request "
        f"`{SKIP_LABEL}`."
    ]


def release_problems(title: str, leftover: list[str]) -> list[str]:
    """A release pull request must have collected every fragment in what it merges into."""
    if not RELEASE_RE.match(title) or not leftover:
        return []
    return [
        "This release leaves changelog fragments uncollected: "
        + ", ".join(sorted(leftover))
        + ". Something merged after the release was prepared; update the branch with main and run "
        "`python3 scripts/ci/changelog_fragments.py collect` again (CONTRIBUTING 4.8)."
    ]


def leftover_fragments(root: Path) -> list[str]:
    return [p.name for p in (root / FRAGMENT_DIR).glob("*.md") if p.name != "README.md"]


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("title", "changelog"):
        print(__doc__, file=sys.stderr)
        return 2
    author = os.environ.get("PR_AUTHOR", "")
    if argv[1] == "title":
        problems = (
            [] if author in BOTS else title_problems(os.environ.get("PR_TITLE", ""))
        )
    else:
        labels = json.loads(os.environ.get("PR_LABELS") or "[]")
        files = os.environ.get("CHANGED_FILES", "").splitlines()
        problems = changelog_problems(files, labels, author) + release_problems(
            os.environ.get("PR_TITLE", ""),
            leftover_fragments(Path(__file__).resolve().parents[2]),
        )
    for p in problems:
        print(f"::error::{p}")
    if not problems:
        print(f"{argv[1]}: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
