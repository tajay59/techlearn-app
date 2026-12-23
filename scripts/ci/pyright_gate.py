"""pyright with a baseline that may only shrink (CONTRIBUTING CD-6, CC-15).

pyright has no baseline of its own, so this reads its JSON output and compares
the errors, counted per file and rule, with tests/pyright-baseline.json:

- more errors of a rule in a file than the baseline allows: fail, listing them;
- fewer: pass, and say so, so the baseline can be lowered (--update).

The critical modules (Test Strategy section 5) are checked in strict mode,
everything else in standard mode, pyright's default. A module asks for strict
mode in its first line, `# pyright: strict`, which VS Code (Pylance) follows
too, whatever folder is open. A critical module without that line fails here;
the list is tests/coverage-critical.toml, the one the coverage gate uses.

Run from the project's folder (a service, or libs/techlearn-common), after
`uv sync`, as CI does:

    npx --yes pyright@1.1.414 --outputjson --pythonpath .venv/bin/python . > pyright.json
    python ../../scripts/ci/pyright_gate.py auth-svc pyright.json
    python ../../scripts/ci/pyright_gate.py auth-svc pyright.json --update   # after fixing some

Only errors count; warnings and information are left to the editor. Nothing
but the standard library, so it runs before or without the project's venv.
"""

import json
import os
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path

TESTS = Path(__file__).resolve().parents[2] / "tests"
BASELINE = TESTS / "pyright-baseline.json"
CRITICAL = TESTS / "coverage-critical.toml"

STRICT = "# pyright: strict"
# A later line of this kind would undo it.
LOOSER = re.compile(r"^\s*#\s*pyright:.*\b(basic|standard)\b", re.MULTILINE)


def not_strict(name: str, root: Path) -> list[str]:
    """What keeps the project's critical modules from strict mode, one line each."""
    entry = tomllib.loads(CRITICAL.read_text(encoding="utf-8")).get(name)
    if entry is None:
        return [f"no [{name}] in tests/{CRITICAL.name}"]
    problems = []
    for rel in entry.get("files", []):
        if not (root / rel).is_file():
            problems.append(f"{rel} is in tests/{CRITICAL.name} but doesn't exist")
            continue
        text = (root / rel).read_text(encoding="utf-8")
        if text.partition("\n")[0].rstrip() != STRICT:
            problems.append(
                f"{rel} is a critical module: its first line must be `{STRICT}`"
            )
        elif LOOSER.search(text):
            problems.append(f"{rel} is a critical module: it must stay in strict mode")
    return problems


def counts(report: dict, root: Path) -> tuple[Counter, dict]:
    """(errors per (file, rule), the diagnostics by the same key)."""
    found: Counter = Counter()
    where: dict = {}
    for d in report.get("generalDiagnostics", []):
        if d.get("severity") != "error":
            continue
        path = Path(d["file"])
        try:
            rel = path.resolve().relative_to(root).as_posix()
        except ValueError:
            rel = path.as_posix()
        key = (rel, d.get("rule") or "(no rule)")
        found[key] += 1
        line = d.get("range", {}).get("start", {}).get("line", -1) + 1
        where.setdefault(key, []).append(
            f"{rel}:{line}: {d.get('message', '').splitlines()[0]}"
        )
    return found, where


def load_baseline() -> dict:
    return json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}


def as_nested(found: Counter) -> dict:
    out: dict = {}
    for (rel, rule), n in sorted(found.items()):
        out.setdefault(rel, {})[rule] = n
    return out


def compare(found: Counter, allowed: dict) -> tuple[list, list]:
    """(keys over the baseline, keys under it), each as (file, rule, now, allowed)."""
    over, under = [], []
    keys = set(found) | {(f, r) for f, rules in allowed.items() for r in rules}
    for rel, rule in sorted(keys):
        now, base = found.get((rel, rule), 0), allowed.get(rel, {}).get(rule, 0)
        if now > base:
            over.append((rel, rule, now, base))
        elif now < base:
            under.append((rel, rule, now, base))
    return over, under


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 2
    name, report_path = args
    text = Path(report_path).read_text(encoding="utf-8")
    try:
        report = json.loads(text)
    except json.JSONDecodeError:
        print(
            f"::error::pyright gave no JSON for {name}; it may have crashed:\n{text[:2000]}"
        )
        return 1
    root = Path(os.getcwd()).resolve()
    problems = not_strict(name, root)
    for problem in problems:
        print(
            f"::error::{name}: {problem} (Test Strategy section 5, CONTRIBUTING CD-6)"
        )
    if problems:
        return 1
    found, where = counts(report, root)
    baseline = load_baseline()

    if "--update" in argv:
        baseline[name] = as_nested(found)
        BASELINE.write_text(
            json.dumps(dict(sorted(baseline.items())), indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"{name}: baseline set to {sum(found.values())} errors")
        return 0

    over, under = compare(found, baseline.get(name, {}))
    total, allowed = (
        sum(found.values()),
        sum(sum(r.values()) for r in baseline.get(name, {}).values()),
    )
    for rel, rule, now, base in over:
        print(
            f"::error file={rel}::pyright {rule}: {now} errors here, the baseline allows {base}"
        )
        for line in where.get((rel, rule), []):
            print(f"    {line}")
    if over:
        print(
            f"{name}: {total} pyright errors, the baseline allows {allowed}. Fix the new ones "
            "(listed above); the baseline only shrinks (CONTRIBUTING CD-6)."
        )
        return 1
    if under:
        print(
            f"::notice::{name}: {allowed - total} fewer pyright errors than the baseline. Lower it: "
            f"python ../../scripts/ci/pyright_gate.py {name} pyright.json --update"
        )
    print(f"{name}: {total} pyright errors, baseline {allowed}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
