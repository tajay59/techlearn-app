"""Coverage gate for one service, or the shared package (Test Strategy TD-2).

Run it from the folder that was measured, after the tests ran under pytest-cov
(`--cov`, which reads [tool.coverage] in that folder's pyproject.toml):

    cd services/tutorial-svc
    uv run --frozen python ../../scripts/ci/coverage_gate.py tutorial-svc

It reads the critical files and their floor from tests/coverage-critical.toml,
prints the coverage of every measured file (reported, never blocking) and of
the critical files together, and fails when the critical files are below the
floor. The figure is coverage.py's branch measure: statements and branches
together, with `branch = true`. In GitHub Actions both tables go into the
job's summary.
"""

import io
import os
import sys
import tomllib
from pathlib import Path

import coverage

ROOT = Path(__file__).resolve().parents[2]
CRITICAL = ROOT / "tests" / "coverage-critical.toml"
TARGET = 90  # TD-2


def report(cov: coverage.Coverage, include: list[str] | None) -> tuple[float, str]:
    out = io.StringIO()
    total = cov.report(include=include, file=out, skip_empty=True, precision=1)
    return total, out.getvalue()


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    name = sys.argv[1]
    entry = tomllib.loads(CRITICAL.read_text(encoding="utf-8")).get(name)
    if entry is None:
        print(
            f"coverage_gate: no [{name}] in {CRITICAL.relative_to(ROOT)}",
            file=sys.stderr,
        )
        return 2

    files = [Path(f) for f in entry.get("files", [])]
    missing = [str(f) for f in files if not f.is_file()]
    if missing:
        print(
            f"coverage_gate: {name}'s critical files {missing} don't exist: update "
            f"{CRITICAL.relative_to(ROOT)} and Test Strategy section 5",
            file=sys.stderr,
        )
        return 1

    cov = coverage.Coverage()
    cov.load()
    overall, overall_text = report(cov, None)
    lines = [
        f"### Coverage: {name}",
        "",
        f"All measured files: **{overall:.1f}%** (reported, not enforced).",
        "",
    ]
    status = 0
    if files:
        floor = float(entry["floor"])
        critical, critical_text = report(cov, [str(f.resolve()) for f in files])
        verdict = "below the floor" if critical < floor else "ok"
        lines += [
            f"Critical files (section 5): **{critical:.1f}%**; floor {floor:g}%, target {TARGET}%: {verdict}.",
            "",
            "```",
            critical_text.rstrip(),
            "```",
            "",
        ]
        print(critical_text)
        print(
            f"{name}: critical files {critical:.1f}% (floor {floor:g}%, target {TARGET}%)"
        )
        if critical < floor:
            print(
                f"::error::{name}: the critical files' coverage fell to {critical:.1f}%, "
                f"below the floor of {floor:g}% in {CRITICAL.relative_to(ROOT)}"
            )
            status = 1
        elif floor < TARGET and critical >= floor + 5:
            print(
                f"::notice::{name}: the critical files reach {critical:.1f}%; raise the floor in "
                f"{CRITICAL.relative_to(ROOT)} to lock that in"
            )
    lines += [
        "<details><summary>Every file</summary>",
        "",
        "```",
        overall_text.rstrip(),
        "```",
        "",
        "</details>",
        "",
    ]
    print(f"{name}: all measured files {overall:.1f}%")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    return status


if __name__ == "__main__":
    sys.exit(main())
