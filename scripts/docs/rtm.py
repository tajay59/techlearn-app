"""Fill in the generated parts of docs/RTM.md, the requirements traceability matrix.

People write each requirement's links by hand: its short name, Design, Built in
and Work cells. This script fills in everything that can be read from other files:

- Priority and the PRD or TRD status, from docs/PRD.md section 6 and docs/TRD.md;
- Cases: the test cases whose *Proves* line names the requirement, from
  docs/testing/cases/*.md;
- Verified: what those cases show (see VERIFIED below), using the *Run* and
  *Today* lines of each case and the automated tests that carry its ID;
- the summary, the mismatches and the requirements with no roadmap item, between
  the <!-- rtm:NAME --> and <!-- /rtm:NAME --> markers.

Run it from the repository root:

    python scripts/docs/rtm.py           # rewrite docs/RTM.md
    python scripts/docs/rtm.py --check   # write nothing; exit 1 if RTM.md is stale

Both fail when a PRD or TRD requirement has no row in RTM.md, a row names no
requirement, a row appears twice, or a case proves an ID that doesn't exist.

An automated test counts for a case when the case ID (e.g. TC-READ-01) appears
in a file under e2e/, tests/, services/*/tests/ or frontend/src (*.spec.ts,
*.test.ts), on a line that doesn't skip it. CI keeps main green, so a test that
exists on main is taken to pass there.

Standard library only.
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RTM = ROOT / "docs" / "RTM.md"
PRD = ROOT / "docs" / "PRD.md"
TRD = ROOT / "docs" / "TRD.md"
CASES = ROOT / "docs" / "testing" / "cases"

ID_RE = re.compile(r"[A-Z]+-\d+")
CASE_ID_RE = re.compile(r"TC-[A-Z]+-\d+")
WORK_RE = re.compile(r"\bP\d-\d+\b|#\d+|\bRoadmap \d+")
GENERATED_COLUMNS = {"Priority", "PRD", "TRD", "Cases", "Verified"}
SKIP_RE = re.compile(r"\.(?:skip|fixme)\(|mark\.(?:skip|xfail)")

# The order the summary lists the verification statuses in.
VERIFIED = [
    "Verified",  # every automatable case has a test; none expected to fail
    "Partly automated",  # some automatable cases have tests; none expected to fail
    "Not yet verified",  # cases exist; no tests yet; none expected to fail
    "By hand",  # only manual cases: results are in the release-test issues
    "Failing",  # a case is expected to fail today, or isn't built
    "No case",  # no case proves it yet
]


def fail(message):
    print(f"rtm: {message}", file=sys.stderr)
    sys.exit(1)


def split_row(line):
    """The cells of a Markdown table row; `\\|` stays inside its cell."""
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def table_rows(lines):
    """Yield (header cells, row cells, line number) for every table body row."""
    header = None
    for n, line in enumerate(lines):
        if not line.startswith("|"):
            header = None
            continue
        cells = split_row(line)
        if header is None:
            header = cells
        elif not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            yield header, cells, n


def section(text, start, end):
    """The text from the heading that starts with `start` up to the one that starts with `end`."""
    a = text.index(start)
    b = text.index(end, a)
    return text[a:b]


def short_status(cell):
    """'Not measured: nothing monitors the site' -> 'Not measured'."""
    return re.split(r"[:(]", cell, maxsplit=1)[0].strip().rstrip(".")


def read_requirements():
    """{id: {"source", "priority", "status"}} from PRD section 6 and TRD sections 3 to 12."""
    reqs = {}
    prd = PRD.read_text(encoding="utf-8")
    trd = TRD.read_text(encoding="utf-8")
    sources = [
        ("PRD", section(prd, "## 6. Requirements", "## 7. ")),
        ("TRD", section(trd, "## 3. Performance", "## 13. ")),
    ]
    for source, text in sources:
        for header, cells, _ in table_rows(text.split("\n")):
            if not ID_RE.fullmatch(cells[0]) or "Status" not in header:
                continue
            if len(cells) != len(header):
                fail(
                    f"{source} row {cells[0]} has {len(cells)} cells, its header {len(header)}"
                )
            row = dict(zip(header, cells, strict=True))
            if cells[0] in reqs:
                fail(f"{cells[0]} appears twice in the PRD and TRD")
            reqs[cells[0]] = {
                "source": source,
                "priority": row.get("Priority", ""),
                "status": short_status(row["Status"]),
            }
    metrics = set(re.findall(r"^\| (M-\d+) \|", prd, re.M))
    return reqs, metrics


def slug(heading):
    """GitHub's anchor for a heading."""
    text = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return text.replace(" ", "-")


def expand(proves, case_id):
    """'NTF-1 to NTF-3, TRD CMP-1, SHOP-2 (APD F-4)' -> ['NTF-1', 'NTF-2', 'NTF-3', 'CMP-1', 'SHOP-2']."""
    ids = []
    for part in proves.split(","):
        part = re.sub(r"\(.*?\)", "", part).strip()
        part = re.sub(r"^(?:PRD|TRD) ", "", part)
        span = re.fullmatch(r"([A-Z]+)-(\d+) to (?:[A-Z]+-)?(\d+)", part)
        if span:
            ids += [f"{span[1]}-{n}" for n in range(int(span[2]), int(span[3]) + 1)]
        elif ID_RE.fullmatch(part):
            ids.append(part)
        else:
            fail(f"{case_id}: can't read '{part}' in its *Proves* line")
    return ids


def outcome(today):
    for word in ("pass", "fail", "not built"):
        if today.startswith(word):
            return word
    return "unknown"


def why(today):
    """Why a case fails: 'fail (FLOW-16)' -> 'FLOW-16'; 'not built (...)' -> 'not built'."""
    if today.startswith("not built"):
        return "not built"
    reason = re.search(r"\((.+?)\)", today)
    return reason[1] if reason else today.split(" ", 1)[0]


def is_done(status):
    """'Live', 'Met' or 'Met on the shared server at idle' count as done."""
    return status == "Live" or status.startswith("Met")


def read_cases():
    cases = []
    for path in sorted(CASES.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        found = re.finditer(r"^### (TC-[A-Z]+-\d+) (.+)\n\n(\*Proves\*.+)$", text, re.M)
        for m in found:
            meta = {}
            for part in m[3].split(" · "):
                kv = re.fullmatch(r"\*(\w+)\* ?(.*)", part.strip())
                if kv:
                    meta[kv[1]] = kv[2]
            for key in ("Proves", "Run", "Today"):
                if key not in meta:
                    fail(f"{m[1]} has no *{key}*")
            cases.append(
                {
                    "id": m[1],
                    "link": f"testing/cases/{path.name}#{slug(m[1] + ' ' + m[2])}",
                    "proves": expand(meta["Proves"], m[1]),
                    "manual": meta["Run"].startswith("manual"),
                    "outcome": outcome(meta["Today"]),
                    "why": why(meta["Today"]),
                }
            )
    counts = Counter(c["id"] for c in cases)
    twice = [i for i, n in counts.items() if n > 1]
    if twice:
        fail(f"case IDs used twice: {', '.join(twice)}")
    return cases


def automated_case_ids():
    """Case IDs that appear in a test file, on a line that doesn't skip the test."""
    files = []
    for pattern in (
        "e2e/**/*",
        "tests/**/*.py",
        "services/*/tests/**/*.py",
        "frontend/src/**/*.spec.ts",
        "frontend/src/**/*.test.ts",
    ):
        files += [
            p
            for p in ROOT.glob(pattern)
            if p.is_file() and p.suffix in (".ts", ".js", ".py")
        ]
    ids = set()
    for path in files:
        for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
            if not SKIP_RE.search(line):
                ids.update(CASE_ID_RE.findall(line))
    return ids


def verify(cases, automated):
    """(status, cell text) for one requirement's cases."""
    if not cases:
        return "No case", "No case"
    failing = [c for c in cases if c["outcome"] in ("fail", "not built")]
    if failing:
        parts = [f"{c['id']} ({c['why']})" for c in failing]
        return "Failing", "Failing: " + "; ".join(parts)
    auto = [c for c in cases if not c["manual"]]
    done = [c for c in auto if c["id"] in automated]
    if not auto:
        return "By hand", "By hand"
    if len(done) == len(auto):
        return "Verified", "Verified"
    if done:
        return "Partly automated", f"Partly automated ({len(done)} of {len(auto)})"
    return "Not yet verified", "Not yet verified"


def replace_block(text, name, body):
    start, end = f"<!-- rtm:{name} -->", f"<!-- /rtm:{name} -->"
    if text.count(start) != 1 or text.count(end) != 1:
        fail(f"RTM.md needs exactly one {start} and one {end}")
    a = text.index(start) + len(start)
    b = text.index(end)
    return text[:a] + "\n" + body.rstrip("\n") + "\n" + text[b:]


def build(text, reqs, metrics, cases, automated):
    by_req = {}
    for c in cases:
        for rid in c["proves"]:
            if rid not in reqs and rid not in metrics:
                fail(
                    f"{c['id']} proves {rid}, which isn't a PRD or TRD requirement or a PRD metric"
                )
            by_req.setdefault(rid, []).append(c)

    lines = text.split("\n")
    seen, rows = set(), {}
    for header, cells, n in table_rows(lines):
        if header[0] != "ID" or not GENERATED_COLUMNS & set(header):
            continue
        rid = cells[0]
        if rid not in reqs:
            fail(f"RTM.md has a row for {rid}, which isn't in the PRD or TRD")
        if rid in seen:
            fail(f"RTM.md has two rows for {rid}")
        if len(cells) != len(header):
            fail(f"RTM.md row {rid} has {len(cells)} cells, its header {len(header)}")
        seen.add(rid)
        req = reqs[rid]
        mine = by_req.get(rid, [])
        status, verified = verify(mine, automated)
        row = dict(zip(header, cells, strict=True))
        row["Priority"] = req["priority"]
        row["PRD"] = row["TRD"] = req["status"]
        row["Cases"] = ", ".join(f"[{c['id']}]({c['link']})" for c in mine) or "—"
        row["Verified"] = verified
        lines[n] = "| " + " | ".join(row[h] for h in header) + " |"
        rows[rid] = {
            **req,
            "verified": status,
            "cell": verified,
            "work": row.get("Work", ""),
            "cases": mine,
        }

    missing = [r for r in reqs if r not in seen]
    if missing:
        fail(f"RTM.md has no row for {', '.join(missing)}")

    text = "\n".join(lines)
    text = replace_block(text, "summary", summary(rows, cases, automated))
    text = replace_block(text, "mismatches", mismatches(rows))
    text = replace_block(text, "no-work", no_work(rows))
    return text


def summary(rows, cases, automated):
    out = ["| | PRD | TRD | All |", "|---|---|---|---|"]

    def count(pred):
        prd = sum(1 for r in rows.values() if r["source"] == "PRD" and pred(r))
        trd = sum(1 for r in rows.values() if r["source"] == "TRD" and pred(r))
        return f"{prd} | {trd} | {prd + trd}"

    out.append(f"| Requirements | {count(lambda r: True)} |")
    for status in VERIFIED:
        out.append(f"| {status} | {count(lambda r, s=status: r['verified'] == s)} |")
    out.append(
        f"| Status in the PRD or TRD contradicted by a case | {count(is_mismatch)} |"
    )
    out.append(f"| Not done, with no roadmap item | {count(lacks_work)} |")
    auto = sum(1 for c in cases if c["id"] in automated)
    out.append("")
    out.append(f"{len(cases)} test cases; {auto} of them have an automated test.")
    return "\n".join(out)


def is_mismatch(r):
    return is_done(r["status"]) and r["verified"] == "Failing"


def lacks_work(r):
    """Not done, or contradicted by a case, and the Work cell names no roadmap item, issue or PR."""
    done = is_done(r["status"]) and r["verified"] != "Failing"
    return not done and not WORK_RE.search(r["work"])


def mismatches(rows):
    found = [(rid, r) for rid, r in rows.items() if is_mismatch(r)]
    if not found:
        return "None."
    out = ["| Requirement | Status | What the cases show |", "|---|---|---|"]
    for rid, r in found:
        out.append(f"| {rid} | {r['source']}: {r['status']} | {r['cell']} |")
    return "\n".join(out)


def no_work(rows):
    found = [(rid, r) for rid, r in rows.items() if lacks_work(r)]
    if not found:
        return "None."
    out = ["| Requirement | Status | Verified |", "|---|---|---|"]
    for rid, r in found:
        out.append(f"| {rid} | {r['source']}: {r['status']} | {r['cell']} |")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="write nothing; exit 1 if docs/RTM.md is out of date",
    )
    args = parser.parse_args()

    reqs, metrics = read_requirements()
    cases = read_cases()
    automated = automated_case_ids()
    old = RTM.read_text(encoding="utf-8")
    new = build(old, reqs, metrics, cases, automated)

    if args.check:
        if new != old:
            fail("docs/RTM.md is out of date: run python scripts/docs/rtm.py")
        print("rtm: docs/RTM.md is up to date")
        return
    if new != old:
        RTM.write_text(new, encoding="utf-8", newline="\n")
        print("rtm: docs/RTM.md updated")
    else:
        print("rtm: docs/RTM.md already up to date")


if __name__ == "__main__":
    main()
