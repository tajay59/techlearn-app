#!/usr/bin/env python3
"""
Staging verification script for Cloudflare R2 / CDN integration.

Run after deploying the R2-enabled asset-svc to staging:

    python scripts/verify_r2.py \
        --api  http://staging.yourdomain.com \
        --cdn  https://cdn.yourdomain.com \
        --token <admin-access-token>

All checks print PASS or FAIL with details. Exit code is 0 if all pass.
"""

import argparse
import sys
from io import BytesIO

try:
    import requests
except ImportError:
    sys.exit("requests not installed — run: pip install requests")

PASS = "\033[32mPASS\033[0m"  # noqa: S105 - the green PASS label, not a password
FAIL = "\033[31mFAIL\033[0m"
failures = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  {PASS}  {label}")
    else:
        print(f"  {FAIL}  {label}" + (f" — {detail}" if detail else ""))
        failures.append(label)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--api", required=True, help="Base API URL, e.g. http://staging.yourdomain.com"
    )
    parser.add_argument(
        "--cdn", required=True, help="CDN base URL, e.g. https://cdn.yourdomain.com"
    )
    parser.add_argument("--token", required=True, help="Admin access token (Bearer)")
    args = parser.parse_args()

    api = args.api.rstrip("/")
    cdn = args.cdn.rstrip("/")
    hdrs = {"Authorization": f"Bearer {args.token}"}
    upload_url = f"{api}/api/v1/assets"

    print("\n=== TechLearn R2 / CDN Staging Verification ===\n")

    # ------------------------------------------------------------------
    # 1. Upload a small test image
    # ------------------------------------------------------------------
    print("[ 1 ] Upload test image")
    pixel_png = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00"
        b"\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    resp = requests.post(
        upload_url,
        headers=hdrs,
        files={"file": ("verify_test.png", BytesIO(pixel_png), "image/png")},
        timeout=30,
    )
    check(
        "Upload returns 202",
        resp.status_code == 202,
        f"got {resp.status_code}: {resp.text[:200]}",
    )
    if resp.status_code != 202:
        print("\nUpload failed — aborting remaining checks.")
        sys.exit(1)

    body = resp.json()
    asset_id = body.get("asset_id", "")
    public_url = body.get("public_url", "")
    check("Response contains asset_id", bool(asset_id), f"got: {body}")
    check(
        "public_url starts with CDN base",
        public_url.startswith(cdn),
        f"public_url={public_url!r}",
    )

    # ------------------------------------------------------------------
    # 2. Fetch asset metadata and confirm storage_backend is s3
    # ------------------------------------------------------------------
    print("\n[ 2 ] Confirm asset stored in R2")
    meta_resp = requests.get(f"{upload_url}/{asset_id}", headers=hdrs, timeout=10)
    check(
        "Asset metadata returns 200",
        meta_resp.status_code == 200,
        f"got {meta_resp.status_code}",
    )
    if meta_resp.status_code == 200:
        meta = meta_resp.json()
        storage_path = meta.get("storage_path", "")
        check(
            "storage_path is an S3 key (no leading /)",
            storage_path and not storage_path.startswith("/"),
            f"storage_path={storage_path!r}",
        )

    # ------------------------------------------------------------------
    # 3. Fetch the public CDN URL directly
    # ------------------------------------------------------------------
    print("\n[ 3 ] CDN delivery")
    if public_url.startswith("http"):
        cdn_resp = requests.get(public_url, timeout=15, allow_redirects=True)
        check(
            "CDN URL returns 200",
            cdn_resp.status_code == 200,
            f"got {cdn_resp.status_code}",
        )
        check(
            "Content-Type is image/*",
            cdn_resp.headers.get("content-type", "").startswith("image/"),
            cdn_resp.headers.get("content-type"),
        )
        cf_ray = cdn_resp.headers.get("cf-ray", "")
        check(
            "Response served via Cloudflare (cf-ray header present)",
            bool(cf_ray),
            "cf-ray header missing — is Cloudflare proxying this domain?",
        )
        cache_status = cdn_resp.headers.get("cf-cache-status", "")
        print(f"         cf-cache-status: {cache_status or '(not present)'}")
    else:
        check(
            "CDN URL is absolute",
            False,
            f"public_url={public_url!r} — is CDN_BASE_URL set in staging .env?",
        )

    # ------------------------------------------------------------------
    # 4. Fetch via /media/{asset_id} on the API — should 301 to CDN
    # ------------------------------------------------------------------
    print("\n[ 4 ] /media redirect to CDN")
    media_resp = requests.get(
        f"{api}/media/{asset_id}",
        headers=hdrs,
        timeout=10,
        allow_redirects=False,
    )
    check(
        "/media/{id} returns 301 (permanent CDN redirect)",
        media_resp.status_code == 301,
        f"got {media_resp.status_code} — is CDN_BASE_URL set?",
    )
    location = media_resp.headers.get("location", "")
    check(
        "Location header points to CDN",
        location.startswith(cdn),
        f"location={location!r}",
    )

    # ------------------------------------------------------------------
    # 5. Deduplication: upload the same bytes again
    # ------------------------------------------------------------------
    print("\n[ 5 ] Content deduplication")
    resp2 = requests.post(
        upload_url,
        headers=hdrs,
        files={"file": ("verify_test_dup.png", BytesIO(pixel_png), "image/png")},
        timeout=30,
    )
    check(
        "Duplicate upload returns 202",
        resp2.status_code == 202,
        f"got {resp2.status_code}",
    )
    if resp2.status_code == 202:
        body2 = resp2.json()
        asset_id2 = body2.get("asset_id", "")
        check(
            "Duplicate gets a different asset_id",
            asset_id2 != asset_id,
            f"same id={asset_id2!r}",
        )
        # Both should resolve to the same CDN path (same physical file)
        url2 = body2.get("public_url", "")
        # The CDN path is the asset_id-keyed URL — different asset_ids, but same
        # underlying S3 key (dedup). Confirm both are reachable.
        cdn_resp2 = requests.get(url2, timeout=15, allow_redirects=True)
        check(
            "Deduplicated asset URL resolves",
            cdn_resp2.status_code == 200,
            f"got {cdn_resp2.status_code}",
        )

    # ------------------------------------------------------------------
    # 6. Clean up test assets
    # ------------------------------------------------------------------
    print("\n[ 6 ] Cleanup")
    for aid in [asset_id, asset_id2 if resp2.status_code == 202 else None]:
        if aid:
            del_resp = requests.delete(f"{upload_url}/{aid}", headers=hdrs, timeout=10)
            check(
                f"Delete asset {aid[:8]}… returns 204",
                del_resp.status_code == 204,
                f"got {del_resp.status_code}",
            )

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print(f"\n{'=' * 48}")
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
