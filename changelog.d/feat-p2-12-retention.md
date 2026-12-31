### Changed

- **Old versions of a tutorial or series no longer pile up.** Versions that were named, restored, sent for review, approved or published are kept for ever, and so are the 50 newest others. The rest are deleted for good every night at 04:00 UTC, after the backup. Versions saved before this release are left alone until an admin of the server runs the migration below. (BLD-7)

### Fixed

- The record of an e-mail that couldn't be sent says what kind of e-mail it was.

### Upgrade

- To clean up older versions too, look first at what would go, then run it with `--apply`: `docker exec -i techlearn-tutorial-svc python - < scripts/migrations/0004-version-pins.py`. It lists each tutorial and changes nothing without `--apply`. What the next night deletes can't be brought back, except from a backup. A version that was published before the audit log existed, and replaced since, isn't recognised.
- Run `scripts/migrations/0005-email-log-payload.py` the same way, in `techlearn-notif-svc`: it removes the content of e-mail records from before 2026-12-16.
- After going back to the previous release and forward again, a version that was reviewed or published in between, and replaced since, counts as an ordinary save.
