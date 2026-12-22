# Changelog entries waiting for a release

Each pull request adds its [CHANGELOG.md](../CHANGELOG.md) entry here, in a file of its own, instead of editing CHANGELOG.md. Two pull requests then never change the same lines, so they merge in any order without a rebase (CONTRIBUTING 4.4).

- **The name** is the branch's, with `/` as `-`: `fix/page-tree-ids` writes `changelog.d/fix-page-tree-ids.md`.
- **The text** is what would stand under *Unreleased*: one or more of the headings *Upgrade*, *Added*, *Changed*, *Deprecated*, *Removed*, *Fixed* and *Security*, each with its bullets, written for the people the change affects. Indent a bullet's further lines by two spaces.

```markdown
### Fixed

- The MQTT admin page shows every topic's latest messages until one is picked. ([FIND-12])
```

CI checks each file (`python3 scripts/ci/changelog_fragments.py check`); `show` prints the *Unreleased* section they would make. The release pull request runs `collect`, which adds them to CHANGELOG.md under *Unreleased*, oldest first, and deletes them; its CI fails if a file is left (CONTRIBUTING 4.8).
