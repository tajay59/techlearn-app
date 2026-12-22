"""pyright with a baseline that may only shrink (CONTRIBUTING CD-6, CC-15).

pyright has no baseline of its own, so this reads its JSON output and compares
the errors, counted per file and rule, with tests/pyright-baseline.json:

- more errors of a rule in a file than the baseline allows: fail, listing them;
- fewer: pass, and say so, so the baseline can be lowered (--update).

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
import sys
from collections import Counter
from pathlib import Path

BASELINE = Path(__file__).resolve().parents[2] / "tests" / "pyright-baseline.json"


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
    found, where = counts(report, Path(os.getcwd()).resolve())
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
