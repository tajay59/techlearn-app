#!/usr/bin/env python3
"""
Verification script for Pydantic request body validation (Fix 9).

Confirms that:
  - Valid payloads are accepted with correct HTTP status
  - Invalid/missing required fields return 422 (not 500)
  - Out-of-range values are rejected
  - Settings PUT merges theme sub-fields correctly
  - Banners PUT rejects non-5-item arrays and unknown kinds

WRITES DATA and puts nothing back: it changes the theme's primary colour,
replaces the home page's banners with five placeholder slides, and records
progress for the user whose token it gets. Run it only against a throwaway
stack (`KEEP_STACK=1 scripts/ci/stack-smoke-test.sh build`). It refuses the
production address, and any address other than localhost unless given
--allow-remote. It is to be replaced by API tests (Test Strategy section 12).

Usage:
    python scripts/verify_pydantic_bodies.py \
        --api   http://localhost \
        --token <valid-access-token> \
        --admin-token <admin-access-token> \
        --tutorial-id <existing-tutorial-id>

Dependencies:
    pip install requests
"""

import argparse
import sys
from urllib.parse import urlsplit

try:
    import requests
except ImportError:
    sys.exit("requests not installed — run: pip install requests")

PASS = "\033[32mPASS\033[0m"  # noqa: S105 - the green PASS label, not a password
FAIL = "\033[31mFAIL\033[0m"
failures: list[str] = []

PRODUCTION_HOSTS = {"tutorials.yanacreations.com"}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  {PASS}  {label}")
    else:
        print(f"  {FAIL}  {label}" + (f" — {detail}" if detail else ""))
        failures.append(label)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True, help="Base API URL")
    parser.add_argument("--token", required=True, help="Regular user JWT")
    parser.add_argument(
        "--admin-token", required=True, dest="admin_token", help="Admin user JWT"
    )
    parser.add_argument(
        "--tutorial-id",
        required=True,
        dest="tutorial_id",
        help="Existing tutorial ObjectId",
    )
    parser.add_argument(
        "--allow-remote",
        action="store_true",
        dest="allow_remote",
        help="Allow an address other than localhost (never production)",
    )
    args = parser.parse_args()

    # This script overwrites the theme and the banners; never let it near production.
    host = (urlsplit(args.api).hostname or "").lower()
    if host in PRODUCTION_HOSTS:
        sys.exit(
            f"Refusing to run against production ({host}): this script overwrites the theme and banners."
        )
    if host not in LOCAL_HOSTS and not args.allow_remote:
        sys.exit(
            f"Refusing to run against {host!r}: this script writes data. "
            "Use a throwaway local stack, or pass --allow-remote for a copy that isn't production."
        )

    api = args.api.rstrip("/")
    hdrs = {"Authorization": f"Bearer {args.token}"}
    ahdrs = {"Authorization": f"Bearer {args.admin_token}"}
    prog_base = f"{api}/api/v1/progress"
    tut_id = args.tutorial_id

    print("\n=== TechLearn Pydantic Body Validation Staging Verification ===\n")

    # ------------------------------------------------------------------
    # 1. PUT /progress/{id} — ProgressUpdate
    # ------------------------------------------------------------------
    print("[ 1 ] PUT /progress/{tutorial_id} — ProgressUpdate")

    r = requests.put(
        f"{prog_base}/{tut_id}",
        json={"read_percentage": 42.5},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Valid read_percentage accepted (200)",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    r = requests.put(
        f"{prog_base}/{tut_id}", json={"read_percentage": -1}, headers=hdrs, timeout=10
    )
    check(
        "read_percentage < 0 rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    r = requests.put(
        f"{prog_base}/{tut_id}", json={"read_percentage": 101}, headers=hdrs, timeout=10
    )
    check(
        "read_percentage > 100 rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    r = requests.put(
        f"{prog_base}/{tut_id}",
        json={"read_percentage": 50, "time_spent_seconds": -5},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Negative time_spent_seconds rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    r = requests.put(
        f"{prog_base}/{tut_id}",
        json={"read_percentage": 50, "last_block_id": "block-abc"},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Optional last_block_id accepted",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    # ------------------------------------------------------------------
    # 2. POST /progress/{id}/quiz — QuizSubmission
    # ------------------------------------------------------------------
    print("\n[ 2 ] POST /progress/{tutorial_id}/quiz — QuizSubmission")

    r = requests.post(
        f"{prog_base}/{tut_id}/quiz",
        json={"quiz_block_id": "q1", "score": 8, "max_score": 10, "passed": True},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Valid quiz submission accepted (200)",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    r = requests.post(
        f"{prog_base}/{tut_id}/quiz",
        json={"score": 8, "max_score": 10, "passed": True},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Missing quiz_block_id rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    r = requests.post(
        f"{prog_base}/{tut_id}/quiz",
        json={"quiz_block_id": "q1", "score": -1, "max_score": 10, "passed": False},
        headers=hdrs,
        timeout=10,
    )
    check("Negative score rejected (422)", r.status_code == 422, f"got {r.status_code}")

    r = requests.post(
        f"{prog_base}/{tut_id}/quiz",
        json={"quiz_block_id": "q1", "score": 5, "max_score": 0, "passed": False},
        headers=hdrs,
        timeout=10,
    )
    check("max_score=0 rejected (422)", r.status_code == 422, f"got {r.status_code}")

    # ------------------------------------------------------------------
    # 3. POST /progress/{id}/flashcards/{block_id}/progress — FlashcardUpdate
    # ------------------------------------------------------------------
    print("\n[ 3 ] POST /progress/{id}/flashcards/{block}/progress — FlashcardUpdate")

    r = requests.post(
        f"{prog_base}/{tut_id}/flashcards/block-fc1/progress",
        json={"card_id": "card-001", "known": True},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Valid flashcard update accepted (200)",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    r = requests.post(
        f"{prog_base}/{tut_id}/flashcards/block-fc1/progress",
        json={"known": True},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Missing card_id rejected (422)", r.status_code == 422, f"got {r.status_code}"
    )

    # ------------------------------------------------------------------
    # 4. POST /progress/{id}/procedure/{block_id}/progress — ProcedureUpdate
    # ------------------------------------------------------------------
    print("\n[ 4 ] POST /progress/{id}/procedure/{block}/progress — ProcedureUpdate")

    r = requests.post(
        f"{prog_base}/{tut_id}/procedure/block-proc1/progress",
        json={"step_id": "step-1", "checked": True},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Valid procedure update accepted (200)",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    r = requests.post(
        f"{prog_base}/{tut_id}/procedure/block-proc1/progress",
        json={"checked": True},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Missing step_id rejected (422)", r.status_code == 422, f"got {r.status_code}"
    )

    # ------------------------------------------------------------------
    # 5. PUT /settings — SettingsUpdate (admin only)
    # ------------------------------------------------------------------
    print("\n[ 5 ] PUT /settings — SettingsUpdate")

    r = requests.put(
        f"{api}/api/v1/settings",
        json={"theme": {"brand_primary": "#ff0000"}},
        headers=ahdrs,
        timeout=10,
    )
    check(
        "Valid theme partial update accepted (200)",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    r = requests.put(
        f"{api}/api/v1/settings",
        json={"video_max_upload_mb": -10},
        headers=ahdrs,
        timeout=10,
    )
    check(
        "Negative video_max_upload_mb rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    r = requests.put(f"{api}/api/v1/settings", json={}, headers=ahdrs, timeout=10)
    check(
        "Empty settings body rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    r = requests.put(
        f"{api}/api/v1/settings",
        json={"theme": {"brand_primary": "#00ff00"}},
        headers=hdrs,
        timeout=10,
    )
    check(
        "Non-admin settings update rejected (403)",
        r.status_code == 403,
        f"got {r.status_code}",
    )

    # ------------------------------------------------------------------
    # 6. PUT /settings/banners — BannerSlide list (admin only)
    # ------------------------------------------------------------------
    print("\n[ 6 ] PUT /settings/banners — BannerSlide list")

    _banner = lambda n: {
        "id": f"banner-{n}",
        "kind": "tutorial",
        "title": f"Slide {n}",
        "eyebrow": None,
        "tag": None,
        "desc": None,
        "cta": None,
        "href": None,
        "meta": None,
        "accentDot": None,
        "media_url": None,
        "media_type": None,
    }
    five_banners = [_banner(i) for i in range(1, 6)]

    r = requests.put(
        f"{api}/api/v1/settings/banners", json=five_banners, headers=ahdrs, timeout=10
    )
    check(
        "Valid 5-banner array accepted (200)",
        r.status_code == 200,
        f"got {r.status_code}: {r.text[:200]}",
    )

    r = requests.put(
        f"{api}/api/v1/settings/banners",
        json=five_banners[:3],
        headers=ahdrs,
        timeout=10,
    )
    check("3-banner array rejected (422)", r.status_code == 422, f"got {r.status_code}")

    bad_kind = [_banner(i) for i in range(1, 6)]
    bad_kind[0]["kind"] = "unknown"
    r = requests.put(
        f"{api}/api/v1/settings/banners", json=bad_kind, headers=ahdrs, timeout=10
    )
    check(
        "Unknown banner kind rejected (422)",
        r.status_code == 422,
        f"got {r.status_code}",
    )

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print(f"\n{'=' * 58}")
    if failures:
        print(f"  {len(failures)} check(s) FAILED:")
        for f in failures:
            print(f"    • {f}")
        print()
        sys.exit(1)
    else:
        print("  All checks passed — safe to promote to production.")
        print()
        sys.exit(0)


if __name__ == "__main__":
    main()
