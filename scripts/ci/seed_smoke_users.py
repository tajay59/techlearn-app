"""Create one active test user per role, for scripts/ci/workflow_check.py.

Runs inside the auth-svc container, which has pymongo, the service's own
password hashing (utils/passwords.py) and a MONGO_URI for its own database
user:

    docker compose exec -T auth-svc python - < scripts/ci/seed_smoke_users.py

Only for the throwaway stack that stack-smoke-test.sh boots. Safe to run
again: existing test users are replaced.
"""
import os
import sys
from datetime import datetime, timezone

from pymongo import MongoClient

sys.path.insert(0, "/app")  # auth-svc's code
from utils.passwords import hash_password_sync  # noqa: E402

PASSWORD = "smoke-Passw0rd!"
ROLES = ["admin", "editor", "author", "student"]

client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000)
db = client[os.environ.get("MONGO_DB_NAME", "techlearn")]
hashed = hash_password_sync(PASSWORD)
now = datetime.now(timezone.utc)

for role in ROLES:
    email = f"smoke-{role}@example.com"
    db.users.delete_many({"email": email})
    db.users.insert_one({
        "username": f"smoke_{role}",
        "email": email,
        "full_name": f"Smoke {role.title()}",
        "hashed_password": hashed,
        "role": role,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
        "last_login": None,
        "preferences": {},
    })
    print(f"seeded {email}")
