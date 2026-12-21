"""Fails when osv-scanner found a High or Critical vulnerability that has a fix
(Security SC-9). Lower ones, and ones with no fixed version yet, are listed
but don't fail the check.

    osv-scanner scan source --format json ... > osv.json
    python scripts/ci/osv_gate.py osv.json

"High" means a CVSS score of 7.0 or more, as osv-scanner reports it for each
group of aliases (max_severity).
"""
import json
import sys

HIGH = 7.0


def fixed_versions(vuln: dict) -> list[str]:
    return sorted({
        event["fixed"]
        for affected in vuln.get("affected", [])
        for rng in affected.get("ranges", [])
        for event in rng.get("events", [])
        if event.get("fixed")
    })


def findings(report: dict):
    for result in report.get("results", []):
        source = result["source"]["path"]
        for pkg in result.get("packages", []):
            name, version = pkg["package"]["name"], pkg["package"].get("version", "?")
            vulns = {v["id"]: v for v in pkg.get("vulnerabilities", [])}
            for group in pkg.get("groups", []):
                try:
                    score = float(group.get("max_severity") or 0)
                except ValueError:
                    score = 0.0
                fixes = sorted({f for vid in group["ids"] if vid in vulns for f in fixed_versions(vulns[vid])})
                yield source, name, version, group["ids"][0], score, fixes


def main(path: str) -> int:
    with open(path, encoding="utf-8") as f:
        report = json.load(f)
    blocking = 0
    for source, name, version, vid, score, fixes in sorted(findings(report), key=lambda x: -x[4]):
        block = score >= HIGH and bool(fixes)
        blocking += block
        mark = "FAIL" if block else "note"
        print(f"{mark}  {score:4.1f}  {name} {version}  {vid}  fixed in {', '.join(fixes) or 'nothing yet'}  ({source})")
    if blocking:
        print(f"\n{blocking} High or Critical vulnerabilities have a fix: update those packages.")
        return 1
    print("\nNo High or Critical vulnerability with a fix.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
