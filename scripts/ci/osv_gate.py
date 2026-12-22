"""Fails when osv-scanner found a High or Critical vulnerability that has a fix
(Security SC-9). Lower ones, and ones with no fixed version yet, are listed
but don't fail the check.

    osv-scanner scan source --format json ... > osv.json
    python scripts/ci/osv_gate.py osv.json

"High" means a CVSS score of 7.0 or more, as osv-scanner reports it for each
group of aliases (max_severity). An advisory with no score is judged by its
database's label (GitHub's CRITICAL, HIGH, MODERATE, LOW); one with neither but
a fix fails too, so that nothing slips through unread.
"""

import json
import sys

HIGH = 7.0
LABELS = {"CRITICAL": 9.0, "HIGH": 7.0, "MODERATE": 4.0, "MEDIUM": 4.0, "LOW": 1.0}
UNKNOWN = None


def fixed_versions(vuln: dict) -> list[str]:
    return sorted(
        {
            event["fixed"]
            for affected in vuln.get("affected", [])
            for rng in affected.get("ranges", [])
            for event in rng.get("events", [])
            if event.get("fixed")
        }
    )


def findings(report: dict):
    for result in report.get("results", []):
        source = result["source"]["path"]
        for pkg in result.get("packages", []):
            name, version = pkg["package"]["name"], pkg["package"].get("version", "?")
            vulns = {v["id"]: v for v in pkg.get("vulnerabilities", [])}
            for group in pkg.get("groups", []):
                try:
                    score = float(group.get("max_severity") or "")
                except ValueError:
                    labels = [
                        LABELS.get(
                            str(
                                (vulns[vid].get("database_specific") or {}).get(
                                    "severity", ""
                                )
                            ).upper()
                        )
                        for vid in group["ids"]
                        if vid in vulns
                    ]
                    known = [x for x in labels if x is not None]
                    score = max(known) if known else UNKNOWN
                fixes = sorted(
                    {
                        f
                        for vid in group["ids"]
                        if vid in vulns
                        for f in fixed_versions(vulns[vid])
                    }
                )
                yield source, name, version, group["ids"][0], score, fixes


def main(path: str) -> int:
    with open(path, encoding="utf-8") as f:
        report = json.load(f)
    blocking = 0
    for source, name, version, vid, score, fixes in sorted(
        findings(report), key=lambda x: -(x[4] if x[4] is not None else 99)
    ):
        block = bool(fixes) and (score is None or score >= HIGH)
        blocking += block
        mark = "FAIL" if block else "note"
        shown = "  ?  " if score is None else f"{score:4.1f}"
        print(
            f"{mark}  {shown}  {name} {version}  {vid}  fixed in {', '.join(fixes) or 'nothing yet'}  ({source})"
        )
    if blocking:
        print(
            f"\n{blocking} High, Critical or unrated vulnerabilities have a fix: update those packages."
        )
        return 1
    print("\nNo High or Critical vulnerability with a fix.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
