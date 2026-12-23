### Changed

- Events between the services carry an ID, a time and a version, and a service drops an event it has already handled: a slow moment in Kafka no longer sends an e-mail or a notification twice. (P1-23)

### Fixed

- An address or request with an ID that isn't well formed gets "not found" everywhere, instead of a server error in some places. (P1-23)
- Times show in the reader's own time zone everywhere. Some were hours off, such as when a version was saved. (P1-23)
