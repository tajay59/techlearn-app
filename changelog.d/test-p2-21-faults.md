### Added

- A fault test: one part of the stack stops at a time (Kafka, Redis, the search service and so on), and a published tutorial must stay readable, then everything must work again when the part is back. Five parts are checked on every pull request, all fourteen before a release.
