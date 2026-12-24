### Added

- **An audit log.** Every review step of a tutorial or series is recorded with who did it, when, the version and the change of status, and so are admins' changes: roles, activation, invitations and deleted accounts, settings, theme and banners, tracks, font pairings, products and MQTT brokers, editing locks released by force and files deleted for good. Entries are kept for 2 years. They hold the names of changed fields, never the values. (PUB-7)
- Admin › Audit log shows it, newest first. It can be narrowed to one kind of thing, one person, or one tutorial's whole history.

### Upgrade

- The log starts empty at this release; earlier steps aren't in it. The old list, made of notifications, is no longer shown.
