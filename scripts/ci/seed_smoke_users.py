"""Create one active test user per role, for scripts/ci/workflow_check.py.

Runs inside the auth-svc container, which has bcrypt and pymongo and a
MONGO_URI for its own database user:

    docker compose exec -T auth-svc python - < scripts/ci/seed_smoke_users.py

Only for the throwaway stack that stack-smoke-test.sh boots. Safe to run
again: existing test users are replaced.
"""
import os
from datetime import datetime, timezone

import bcrypt
from pymongo import MongoClient

PASSWORD = "smoke-Passw0rd!"
ROLES = ["admin", "editor", "author", "student"]

client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=10000)
db = client[os.environ.get("MONGO_DB_NAME", "techlearn")]
hashed = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=10)).decode()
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
