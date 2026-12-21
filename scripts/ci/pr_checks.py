#!/usr/bin/env python3
"""Pull-request checks that need no service: the title and the changelog.

    python3 scripts/ci/pr_checks.py title       # PR_TITLE
    python3 scripts/ci/pr_checks.py changelog   # PR_LABELS (JSON list), PR_AUTHOR, CHANGED_FILES

Both read the pull request from environment variables, never from the command
line, so that a title can't be read as shell. They print why they fail and exit 1.
Rules: CONTRIBUTING sections 4.3 (CC-11) and 4.4 (changelog CL-6).
"""

from __future__ import annotations

import json
import os
import re
import sys

TYPES = ("feat", "fix", "docs", "test", "refactor", "perf", "build", "ci", "chore", "revert")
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
        problems.append(f"The summary is {len(summary)} characters; keep it to {SUMMARY_MAX}.")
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


def changelog_problems(files: list[str], labels: list[str], author: str) -> list[str]:
    if author in BOTS or SKIP_LABEL in labels:
        return []
    if "CHANGELOG.md" in files or not needs_changelog(files):
        return []
    return [
        "This pull request changes more than documentation but not CHANGELOG.md. "
        "Add the change under *Unreleased* (CONTRIBUTING 4.4), or, if no reader "
        f"would notice it, label the pull request `{SKIP_LABEL}`."
    ]


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("title", "changelog"):
        print(__doc__, file=sys.stderr)
        return 2
    author = os.environ.get("PR_AUTHOR", "")
    if argv[1] == "title":
        problems = [] if author in BOTS else title_problems(os.environ.get("PR_TITLE", ""))
    else:
        labels = json.loads(os.environ.get("PR_LABELS") or "[]")
        files = os.environ.get("CHANGED_FILES", "").splitlines()
        problems = changelog_problems(files, labels, author)
    for p in problems:
        print(f"::error::{p}")
    if not problems:
        print(f"{argv[1]}: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
