### Added

- `pull-backups.ps1` can report to an Uptime Kuma push monitor instead of Healthchecks.io: each good copy, and each fault it finds. (TRD AVL-2)

### Changed

- Backups are kept by day: the newest of each of the last 7 days that have one, plus the 2 newest, instead of the newest 7. Each deploy makes a backup too, so a day of deploys no longer pushes out the nights before it. `pull-backups.ps1` keeps the same on the PC. In `backup.env`, `KEEP_DAYS` and `KEEP_NEWEST` replace `KEEP`; in the script, `-KeepDays` and `-KeepNewest` replace `-Keep`. (TRD AVL-2)
- `scripts/backup/README.md`: the PC's scheduled task also runs on battery power, and waits 3 minutes after logon for the network.
