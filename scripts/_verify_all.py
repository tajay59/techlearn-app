#!/usr/bin/env python3
"""Static verification suite for all 14 production-readiness fixes."""
import pathlib, sys, re

PASS = "\033[32mPASS\033[0m"
FAIL = "\033[31mFAIL\033[0m"
failures = []
total = [0]

def check(label, ok, detail=""):
    total[0] += 1
    if ok:
        print(f"  {PASS}  {label}")
    else:
        print(f"  {FAIL}  {label}" + (f" — {detail}" if detail else ""))
        failures.append(label)

ROOT = pathlib.Path(".")

def read(p):
    return (ROOT / p).read_text(encoding="utf-8")

# -----------------------------------------------------------------------
print("\n=== Fix 1: Kong Redis rate limiting ===")
kong = read("kong/kong.yml")
check("policy: redis present",       "policy: redis" in kong)
check("redis_host: redis present",   "redis_host: redis" in kong)
check("redis_port: 6379 present",    "redis_port: 6379" in kong)
check("No remaining policy: local",  "policy: local" not in kong)

# -----------------------------------------------------------------------
print("\n=== Fix 2: WebSocket credentials expire (single-use tickets, TAD RISK-12) ===")
notif_ws = read("services/tutorial-svc/websockets/notifications.py")
notif_router = read("services/tutorial-svc/routers/notifications.py")
check("ticket consumed once (GETDEL)",     "getdel(" in notif_ws)
check("ticket expires",                    "WS_TICKET_TTL" in notif_router and "ex=WS_TICKET_TTL" in notif_router)
check("no access token in the socket URL", "token" not in notif_ws.split('"""', 2)[-1])

# -----------------------------------------------------------------------
print("\n=== Fix 3: WebSocket origin validation ===")
check("origin checked",                    "origin_allowed" in notif_ws)
check("close(code=4000) on bad origin",    "4000" in notif_ws)
check("ws_allowed_origins in config",      "ws_allowed_origins" in read("services/tutorial-svc/config.py"))
mqtt_ws = read("services/tutorial-svc/websockets/mqtt_ws.py")
check("origin checked in mqtt_ws too",     "origin_allowed" in mqtt_ws)

# -----------------------------------------------------------------------
print("\n=== Fix 4: print() -> structlog ===")
for svc, fpath in [
    ("auth-svc register", "services/auth-svc/routers/register.py"),
    ("user-svc users",    "services/user-svc/routers/users.py"),
]:
    src = read(fpath)
    check(f"No bare print() in {svc}", "print(" not in src)

for svc, fpath in [
    ("auth-svc", "services/auth-svc/main.py"),
    ("user-svc", "services/user-svc/main.py"),
]:
    src = read(fpath)
    check(f"structlog.configure() in {svc}", "structlog.configure" in src)

# -----------------------------------------------------------------------
print("\n=== Fix 5: MongoDB connection timeouts ===")
for svc in ["auth-svc","user-svc","tutorial-svc","asset-svc","settings-svc",
            "search-svc","mqtt-svc","shop-svc","notif-svc"]:
    src = read(f"services/{svc}/db/mongodb.py")
    check(f"{svc}: serverSelectionTimeoutMS", "serverSelectionTimeoutMS" in src)
    check(f"{svc}: connectTimeoutMS",         "connectTimeoutMS" in src)

# -----------------------------------------------------------------------
print("\n=== Fix 6: Cloudflare R2 / CDN integration ===")
s3 = read("services/asset-svc/storage/s3.py")
check("cdn_base_url param in S3StorageBackend",  "cdn_base_url" in s3)
check("301 permanent CDN redirect",              "301" in s3)
cfg6 = read("services/asset-svc/config.py")
check("cdn_base_url in asset-svc config",        "cdn_base_url" in cfg6)
check("R2 endpoint comment in config",           "r2.cloudflarestorage" in cfg6.lower() or "R2" in cfg6)
init6 = read("services/asset-svc/storage/__init__.py")
check("cdn_base_url passed to S3StorageBackend", "cdn_base_url" in init6)
ar = read("services/asset-svc/routers/assets.py")
check("_public_url uses cdn_base_url",           "cdn_base_url" in ar)
req6 = read("services/asset-svc/pyproject.toml")
check("boto3 in dependencies",                   "boto3" in req6)
check("verify_r2.py script exists",              (ROOT / "scripts/verify_r2.py").exists())

# -----------------------------------------------------------------------
print("\n=== Fix 7: Redis pub/sub WebSocket fan-out ===")
hub = read("services/tutorial-svc/websockets/hub.py")
check("pubsub.subscribe used",            "_pubsub.subscribe" in hub)
check("one shared reader per worker",     "_pubsub.get_message" in hub)
check("pubsub.unsubscribe on disconnect", "_pubsub.unsubscribe" in hub)
check("pubsub.aclose() cleanup",          "_pubsub.aclose()" in hub)
check("No in-process _connections dict",  "_connections" not in hub)
check("send_to_user publishes to Redis",  ".publish(f\"notifications:{user_id}\"" in hub)
check("send_to_role present",             "send_to_role" in hub)
check("verify_ws_fanout.py exists",       (ROOT / "scripts/verify_ws_fanout.py").exists())

# -----------------------------------------------------------------------
print("\n=== Fix 8: Security headers middleware ===")
for svc in ["auth-svc","user-svc","tutorial-svc","asset-svc","settings-svc",
            "search-svc","mqtt-svc","shop-svc","notif-svc"]:
    src = read(f"services/{svc}/main.py")
    check(f"{svc}: SecurityHeadersMiddleware", "SecurityHeadersMiddleware" in src)
    check(f"{svc}: X-Content-Type-Options",    "X-Content-Type-Options" in src)
    check(f"{svc}: HSTS on HTTPS only",        "Strict-Transport-Security" in src and "https" in src)

# -----------------------------------------------------------------------
print("\n=== Fix 9: Pydantic request body models ===")
prog = read("services/tutorial-svc/routers/progress.py")
check("No body: dict in progress.py",    "body: dict" not in prog)
check("ProgressUpdate model",            "class ProgressUpdate" in prog)
check("QuizSubmission model",            "class QuizSubmission" in prog)
check("FlashcardUpdate model",           "class FlashcardUpdate" in prog)
check("ProcedureUpdate model",           "class ProcedureUpdate" in prog)
check("ge=0 le=100 on read_percentage",  "ge=0" in prog and "le=100" in prog)
check("ge=1 on max_score",              "ge=1" in prog)

sr = read("services/settings-svc/routers/settings.py")
check("No body: dict in settings.py",   "body: dict" not in sr)
check("No list = Body in settings.py",  "list = Body" not in sr)
check("SettingsUpdate model",           "class SettingsUpdate" in sr)
check("BannerSlide model",              "class BannerSlide" in sr)
check("ThemeUpdate model",              "class ThemeUpdate" in sr)
check("kind pattern constraint",        "pattern" in sr)
check("video_max_upload_mb gt=0",       "gt=0" in sr)
check("Empty body rejected (422)",      "No fields to update" in sr)
check("verify_pydantic_bodies.py exists", (ROOT / "scripts/verify_pydantic_bodies.py").exists())

# -----------------------------------------------------------------------
print("\n=== Fix 10: Account lockout ===")
auth = read("services/auth-svc/routers/auth.py")
check("_LOCKOUT_THRESHOLD defined",    "_LOCKOUT_THRESHOLD" in auth)
check("_LOCKOUT_WINDOW defined",       "_LOCKOUT_WINDOW" in auth)
check("_check_lockout called",         "_check_lockout" in auth)
check("_record_failure called",        "_record_failure" in auth)
check("_clear_failures called",        "_clear_failures" in auth)

# -----------------------------------------------------------------------
print("\n=== Fix 11: Deep health checks (HTTP 503) ===")
for svc in ["auth-svc","user-svc","tutorial-svc","asset-svc","settings-svc",
            "search-svc","mqtt-svc","shop-svc","notif-svc"]:
    src = read(f"services/{svc}/main.py")
    check(f"{svc}: /health endpoint",    "/health" in src or '"health"' in src)
    check(f"{svc}: 503 status code",     "503" in src)
    check(f"{svc}: MongoDB ping",        "ping" in src)

# -----------------------------------------------------------------------
print("\n=== Fix 12: Kafka retry + consumer error logging ===")
for svc in ["auth-svc","tutorial-svc","user-svc","settings-svc","asset-svc","shop-svc"]:
    prod = read(f"services/{svc}/kafka/producer.py")
    check(f"{svc} producer: retry loop",       "_retries" in prod or "attempt" in prod)
    check(f"{svc} producer: exponential sleep", "asyncio.sleep" in prod)
    check(f"{svc} producer: error logged",      "log.error" in prod)

for svc in ["tutorial-svc","search-svc"]:
    consumer = read(f"services/{svc}/kafka/runner.py")
    check(f"{svc} consumer: errors logged",     "log.error" in consumer)
    bare_pass = bool(re.search(r"except\s+Exception\s*:\s*\n\s*pass", consumer))
    check(f"{svc} consumer: no bare except pass", not bare_pass)

# -----------------------------------------------------------------------
print("\n=== Fix 13: Fernet key validation at startup ===")
crypto = read("services/mqtt-svc/services/crypto.py")
check("validate_fernet_key defined",         "validate_fernet_key" in crypto)
check("RuntimeError on missing key",         "RuntimeError" in crypto and "not set" in crypto)
check("RuntimeError on invalid key",         "invalid" in crypto.lower())
mqtt_main = read("services/mqtt-svc/main.py")
check("validate_fernet_key in lifespan",     "validate_fernet_key" in mqtt_main)

# -----------------------------------------------------------------------
print("\n=== Fix 14: Autocannon baseline load tests ===")
check("baseline_load_test.js exists", (ROOT / "scripts/baseline_load_test.js").exists())
check("scripts/package.json exists",  (ROOT / "scripts/package.json").exists())
js = read("scripts/baseline_load_test.js")
check("p99 threshold defined",         "p99_ms" in js and "THRESHOLDS" in js)
check("error rate threshold defined",  "error_rate" in js and "errors" in js)
check("--compare regression mode",     "compareToBaseline" in js)
check("results saved to JSON file",    "writeFileSync" in js)
check("baseline_results.json gitignored", "baseline_results.json" in read(".gitignore"))
check("10 or more scenarios",          js.count("name:") >= 10)

# -----------------------------------------------------------------------
print(f"\n{'='*62}")
print(f"  Static checks run: {total[0]}")
if failures:
    print(f"  FAILED: {len(failures)}")
    for f in failures:
        print(f"    x  {f}")
    print()
    sys.exit(1)
else:
    print(f"  ALL {total[0]} CHECKS PASSED")
    print()
    print("  NOTE: Live integration tests require the Docker staging")
    print("  environment. Run the verify_* scripts against staging:")
    print("    python scripts/verify_r2.py         --api ... --cdn ... --token ...")
    print("    python scripts/verify_ws_fanout.py  --ws  ... --redis ... --token ... --user-id ...")
    print("    python scripts/verify_pydantic_bodies.py --api ... --token ... --admin-token ... --tutorial-id ...")
    print("    node  scripts/baseline_load_test.js --api ... --token ... --tutorial-id ...")
    print()
