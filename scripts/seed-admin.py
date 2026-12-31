"""
Create the first admin user.

Usage (local development, with MongoDB reachable from your machine):
    python scripts/seed-admin.py

Usage (Docker deployment, e.g. the production server):
    cd /opt/techlearn
    docker compose run --rm --no-deps -v ./scripts/seed-admin.py:/seed-admin.py:ro \
        auth-svc python /seed-admin.py

    MONGO_URI there points at the `mongodb` service, a name that only resolves
    inside the stack's Docker network, so the script has to run in a container
    on that network. The auth-svc image already has its dependencies.

Reads MONGO_URI and MONGO_DB_NAME from the environment (or .env).
"""

import asyncio
import os
import sys
from datetime import UTC, datetime
from getpass import getpass

from dotenv import load_dotenv

load_dotenv()


async def main() -> None:
    mongo_uri = os.environ.get("MONGO_URI")
    db_name = os.environ.get("MONGO_DB_NAME", "techlearn")

    if not mongo_uri:
        sys.exit(
            "ERROR: MONGO_URI is not set. Copy .env.example to .env and fill it in."
        )

    try:
        from argon2 import PasswordHasher, profiles
        from pymongo import AsyncMongoClient
        from pymongo.collation import Collation
        from pymongo.errors import PyMongoError
    except ImportError:
        sys.exit(
            "Missing dependencies. Run: pip install pymongo[srv] argon2-cffi python-dotenv"
        )

    # Check the connection before asking for credentials, and fail in seconds, not 30.
    client: AsyncMongoClient = AsyncMongoClient(
        mongo_uri, serverSelectionTimeoutMS=5000
    )
    try:
        await client.admin.command("ping")
    except PyMongoError as exc:
        await client.close()
        sys.exit(
            f"ERROR: cannot reach MongoDB ({exc.__class__.__name__}).\n"
            "If MONGO_URI points at the `mongodb` service, run this script inside the stack:\n"
            "    docker compose run --rm --no-deps -v ./scripts/seed-admin.py:/seed-admin.py:ro \\\n"
            "        auth-svc python /seed-admin.py"
        )
    db = client[db_name]

    username = input("Admin username: ").strip()
    full_name = input(f"Full name [{username}]: ").strip() or username
    email = input("Admin email (used to log in): ").strip().lower()
    password = getpass("Admin password: ")

    if not username or not email or not password:
        await client.close()
        sys.exit("All fields are required.")

    # As services/auth-svc/utils/passwords.py: Argon2id, RFC 9106's second profile (TRD SEC-2).
    hashed = PasswordHasher.from_parameters(profiles.RFC_9106_LOW_MEMORY).hash(password)

    # Addresses are compared without case (techlearn_common.emails).
    existing = await db.users.find_one(
        {"email": email}, collation=Collation(locale="en", strength=2)
    ) or await db.users.find_one({"username": username})
    if existing:
        await client.close()
        sys.exit(
            f"ERROR: A user with that email or username already exists (role: {existing.get('role')})."
        )

    doc = {
        "username": username,
        "email": email,
        "full_name": full_name,  # auth-svc /me and user-svc read it
        "hashed_password": hashed,
        "role": "admin",
        "is_active": True,
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
        "last_login": None,
    }

    result = await db.users.insert_one(doc)
    await client.close()

    print(f"Admin user created: {username} ({email})  [id: {result.inserted_id}]")
    print(
        "At the first sign-in you'll set up an authenticator app: have your phone at hand."
    )


if __name__ == "__main__":
    asyncio.run(main())
