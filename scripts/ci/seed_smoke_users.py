"""Create the test users: one active user per role, a second student, an editor
who hasn't set up the second factor yet, and a deactivated user. For
scripts/ci/workflow_check.py and tests/seed/seed.py (Test Strategy section 7.2).

The admin and the editor have a second factor, as those roles must (ADR-0031).
Their app's secret is the known one below, so workflow_check.py can work out the
codes. Nothing is switched off for the tests: they sign in in two steps.

Runs inside the auth-svc container, which has pymongo, the service's own
password hashing (utils/passwords.py) and a MONGO_URI for its own database
user:

    docker compose exec -T auth-svc python - < scripts/ci/seed_smoke_users.py

Only for the throwaway stack that stack-smoke-test.sh boots. Safe to run
again: a test user who exists keeps their ID, and so their tutorials; the rest
is set back to what is written here.
"""

import os
import sys
from datetime import UTC, datetime

from pymongo import MongoClient

sys.path.insert(0, "/app")  # auth-svc's code
from utils import second_factor  # noqa: E402
from utils.passwords import hash_password_sync  # noqa: E402

PASSWORD = "smoke-Passw0rd!"
# The same in workflow_check.py: RFC 6238's own test secret, for this throwaway stack only.
TOTP_SECRET = b"12345678901234567890"  # gitleaks:allow
USERS = [
    # name, role, may sign in
    ("admin", "admin", True),
    ("editor", "editor", True),
    ("author", "author", True),
    ("viewer", "viewer", True),
    ("student", "viewer", True),
    ("second-student", "student", True),  # as someone who signed up before 0010
    ("new-editor", "editor", True),
    ("inactive", "viewer", False),
]

client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000)
db = client[os.environ.get("MONGO_DB_NAME", "techlearn")]
hashed = hash_password_sync(PASSWORD)
now = datetime.now(UTC)

for name, role, is_active in USERS:
    email = f"smoke-{name}@example.com"
    user = {
        "username": f"smoke_{name.replace('-', '_')}",
        "email": email,
        "full_name": f"Smoke {name.replace('-', ' ').title()}",
        "hashed_password": hashed,
        "role": role,
        "is_active": is_active,
        "updated_at": now,
        "last_login": None,
    }
    update = {"$set": user, "$setOnInsert": {"created_at": now}}
    if second_factor.is_required(role) and name != "new-editor":
        user["mfa"] = {
            "totp_secret_enc": second_factor.encrypt(TOTP_SECRET),
            "enrolled_at": now,
            "last_step": 0,
            "recovery_codes": [],
        }
    else:
        update["$unset"] = {"mfa": ""}
    db.users.update_one({"email": email}, update, upsert=True)
    print(f"seeded {email}")
