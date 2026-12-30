### Added

- A fault test: one part of the stack stops at a time (Kafka, Redis, the search service and so on), and a published tutorial must stay readable, then everything must work again when the part is back. It runs on `main`, before a release.
