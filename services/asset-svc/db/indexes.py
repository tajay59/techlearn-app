"""Indexes of `assets` and `asset_refs`, which this service owns.

`uploaded_by`, then the trash and the time: an uploader's own files. The others
start with `deleted_at`, because every list is of live files or of the trash.
"""

from pymongo import ASCENDING, DESCENDING, TEXT

from techlearn_common.indexes import EVENT_INDEXES, Index

INDEXES: list[Index] = [
    ("assets", [("original_name", TEXT)], {}),
    (  # a file uploaded before, for sharing its copy
        "assets",
        [("content_hash", ASCENDING), ("deleted_at", ASCENDING)],
        {"name": "assets_content_hash_deleted"},
    ),
    (  # the library as it opens: every live file, the newest first
        "assets",
        [("deleted_at", ASCENDING), ("uploaded_at", DESCENDING)],
        {"name": "assets_list_time"},
    ),
    (
        "assets",
        [
            ("deleted_at", ASCENDING),
            ("asset_type", ASCENDING),
            ("uploaded_at", DESCENDING),
        ],
        {"name": "assets_list_type_time"},
    ),
    (
        "assets",
        [
            ("deleted_at", ASCENDING),
            ("purpose", ASCENDING),
            ("uploaded_at", DESCENDING),
        ],
        {"name": "assets_list_purpose_time"},
    ),
    (
        "assets",
        [
            ("deleted_at", ASCENDING),
            ("tags", ASCENDING),
            ("uploaded_at", DESCENDING),
        ],
        {"name": "assets_list_tag_time"},
    ),
    (
        "assets",
        [
            ("uploaded_by", ASCENDING),
            ("deleted_at", ASCENDING),
            ("uploaded_at", DESCENDING),
        ],
        {"name": "assets_user_deleted_time"},
    ),
    ("assets", [("deleted_at", DESCENDING)], {"name": "assets_trash_time"}),
    (
        "asset_refs",
        [("asset_id", ASCENDING), ("tutorial_id", ASCENDING), ("block_id", ASCENDING)],
        {"unique": True},
    ),
    *EVENT_INDEXES,
]
