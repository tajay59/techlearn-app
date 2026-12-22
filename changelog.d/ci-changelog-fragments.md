### Changed

- A pull request's changelog entry goes in a file of its own, `changelog.d/<branch>.md`, instead of CHANGELOG.md, so pull requests no longer conflict on it; the release pull request joins them into CHANGELOG.md (`scripts/ci/changelog_fragments.py collect`), and its CI fails if one is left behind. Entries already under *Unreleased* stay. (CONTRIBUTING 4.4, 4.8)
- CI starts the API tests' MongoDB and Redis a second time if the first start fails, after printing their logs.
