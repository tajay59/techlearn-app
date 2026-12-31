"""Indexes of `sessions` (ADR-0030), which this service owns: a person's open
sessions, and each record goes when its 30 days are over."""

from pymongo import ASCENDING

from techlearn_common.indexes import EVENT_INDEXES, Index

INDEXES: list[Index] = [
    ("sessions", [("user_id", ASCENDING), ("ended_at", ASCENDING)], {}),
    ("sessions", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0}),
    *EVENT_INDEXES,
]
