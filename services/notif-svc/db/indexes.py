"""Indexes of `email_logs`, which this service owns: found by address when an
account is deleted, and each record goes after 90 days (Data Schema D-4)."""

from pymongo import ASCENDING

from techlearn_common.emails import ANY_CASE
from techlearn_common.indexes import DAY, EVENT_INDEXES, Index

EMAIL_LOG_TTL = 90 * DAY

INDEXES: list[Index] = [
    ("email_logs", [("to", ASCENDING)], {"name": "to_any_case", "collation": ANY_CASE}),
    ("email_logs", [("created_at", ASCENDING)], {"expireAfterSeconds": EMAIL_LOG_TTL}),
    *EVENT_INDEXES,
]
