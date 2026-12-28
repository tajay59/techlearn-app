#!/usr/bin/env python3
"""Changelog fragments: each pull request's entry, in a file of its own under
changelog.d/, until a release joins them into CHANGELOG.md (CONTRIBUTING 4.4).

    python3 scripts/ci/changelog_fragments.py check     # every fragment is well formed
    python3 scripts/ci/changelog_fragments.py show      # the Unreleased section they would make
    python3 scripts/ci/changelog_fragments.py collect   # write them into CHANGELOG.md, delete them

A fragment is Markdown: one or more of CHANGELOG.md's headings, each with its
bullets, exactly as they would stand under *Unreleased*:

    ### Added

    - What changed, for the people it affects. ([FIND-1])

One file per branch (changelog.d/<branch, with / as ->.md), so two pull
requests never edit the same lines and merge in any order. `collect` adds the
bullets under *Unreleased*, oldest fragment first (by the commit that added
it), keeping what is already there, and deletes the files; the release pull
request then moves *Unreleased* under its version as before.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

HEADINGS = ("Upgrade", "Added", "Changed", "Deprecated", "Removed", "Fixed", "Security")
FRAGMENT_DIR = "changelog.d"
# Only a release pull request may write this (ADR-0032): it holds for every
# Upgrade step of the release, and a fragment knows only its own.
RELEASE_ONLY = "**deploys by itself"
UNRELEASED = "## [Unreleased]\n"
HEADING_RE = re.compile(r"^### (.+?)\s*$")

Sections = dict[
    str, list[str]
]  # heading -> its bullets, each bullet's text with its continuation lines


def parse(text: str, name: str = "fragment") -> tuple[Sections, list[str]]:
    """The bullets under each heading, and what is wrong with the text."""
    sections: Sections = {}
    problems: list[str] = []
    current: str | None = None
    bullet: list[str] | None = None

    def close() -> None:
        nonlocal bullet
        if bullet is not None and current is not None:
            sections[current].append("\n".join(bullet).rstrip())
        bullet = None

    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            if bullet is not None:
                bullet.append("")
            continue
        m = HEADING_RE.match(line)
        if m:
            close()
            current = m[1]
            if current not in HEADINGS:
                problems.append(
                    f"{name}:{n}: `### {current}` isn't a heading. Use one of: {', '.join(HEADINGS)}."
                )
            if current in sections:
                problems.append(
                    f"{name}:{n}: `### {current}` comes twice; put its bullets under one heading."
                )
            sections.setdefault(current, [])
        elif current is None:
            problems.append(
                f"{name}:{n}: text before the first heading; start with `### Added` or another heading."
            )
        elif line.startswith("- "):
            close()
            bullet = [line]
        elif line.startswith("  ") and bullet is not None:
            bullet.append(line)
        else:
            problems.append(
                f"{name}:{n}: each entry is a bullet (`- `); indent its further lines by two spaces."
            )
        if RELEASE_ONLY in line.lower():
            problems.append(
                f"{name}:{n}: only the release pull request says that a release deploys by itself"
                " (CONTRIBUTING 4.8)."
            )
    close()
    if not sections and not problems:
        problems.append(f"{name}: no heading and no bullet; the file is empty.")
    for heading, bullets in sections.items():
        if not bullets:
            problems.append(f"{name}: `### {heading}` has no bullet.")
    for heading in sections:
        sections[heading] = [b.rstrip("\n") for b in sections[heading]]
    return sections, problems


def fragments(root: Path) -> list[Path]:
    """The fragment files, oldest first by the commit that added each."""
    files = [p for p in (root / FRAGMENT_DIR).glob("*.md") if p.name != "README.md"]

    def added(p: Path) -> tuple[int, str]:
        try:
            out = subprocess.run(  # noqa: S603 - git, on a path from this script's own glob
                [
                    "git",
                    "log",
                    "--diff-filter=A",
                    "--format=%ct",
                    "--",
                    str(p.relative_to(root)),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.split()
        except (OSError, subprocess.CalledProcessError):
            out = []
        # Not committed yet: it sorts last.
        return (int(out[-1]) if out else 2**62, p.name)

    return sorted(files, key=added)


def merge(into: Sections, more: Sections) -> None:
    for heading, bullets in more.items():
        into.setdefault(heading, []).extend(bullets)


def render(sections: Sections) -> str:
    order = sorted(
        sections, key=lambda h: HEADINGS.index(h) if h in HEADINGS else len(HEADINGS)
    )
    return "".join(
        f"### {h}\n\n" + "\n".join(sections[h]) + "\n\n" for h in order if sections[h]
    )


def unreleased_span(changelog: str) -> tuple[int, int]:
    """Where the Unreleased section's body starts and ends."""
    start = changelog.index(UNRELEASED) + len(UNRELEASED)
    end = changelog.find("\n## [", start)
    return start, (len(changelog) if end < 0 else end + 1)


def load_all(root: Path) -> tuple[list[Path], Sections, list[str]]:
    files = fragments(root)
    joined: Sections = {}
    problems: list[str] = []
    for p in files:
        sections, bad = parse(p.read_text(encoding="utf-8"), f"{FRAGMENT_DIR}/{p.name}")
        problems += bad
        merge(joined, sections)
    return files, joined, problems


def collect(root: Path) -> str:
    """Write the fragments into CHANGELOG.md's Unreleased section and delete them."""
    files, joined, problems = load_all(root)
    if problems:
        raise ValueError("\n".join(problems))
    path = root / "CHANGELOG.md"
    text = path.read_text(encoding="utf-8")
    start, end = unreleased_span(text)
    existing, bad = (
        parse(text[start:end], "CHANGELOG.md Unreleased")
        if text[start:end].strip()
        else ({}, [])
    )
    if bad:
        raise ValueError("\n".join(bad))
    merge(existing, joined)
    path.write_text(
        text[:start] + "\n" + render(existing) + text[end:].lstrip("\n"),
        encoding="utf-8",
        newline="\n",
    )
    for p in files:
        p.unlink()
    return f"collected {len(files)} fragment(s): " + ", ".join(p.name for p in files)


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[2]
    if len(argv) != 2 or argv[1] not in ("check", "show", "collect"):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[1] == "collect":
        try:
            print(collect(root))
        except ValueError as e:
            print(e, file=sys.stderr)
            return 1
        return 0
    files, joined, problems = load_all(root)
    for p in problems:
        print(f"::error::{p}")
    if problems:
        return 1
    if argv[1] == "show":
        print(render(joined), end="")
    else:
        print(f"check: ok ({len(files)} fragment(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
