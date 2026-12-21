## What and why

<!-- What changes, and why it's needed. Link the issue: Fixes #123 -->

## How it was tested

<!-- The tests added or changed; what was run by hand, if anything. -->

## Documents updated

<!-- Which documents in docs/ changed (section 9 of CONTRIBUTING.md), or "none needed". -->

## Checklist

- [ ] The title follows the commit convention, with `!` if it breaks the API or an event
- [ ] Tests cover the change, or a waiver is written above with its reason
- [ ] The documents this change makes stale are updated; fixed findings are marked
- [ ] `CHANGELOG.md` lists this change under *Unreleased*, or the pull request is labelled `no-changelog`
- [ ] No secrets, keys, personal data or production data in the diff
- [ ] New dependencies: licence and cost named, and allowed by CD-4
- [ ] Database changes are additive; the previous release still runs
- [ ] New API prefix: Kong route and methods added. New public route: rate limit
- [ ] Events are published after the database write; consumers tolerate repeats
- [ ] Code copied into every service is changed in every copy
- [ ] Interface: tokens only (no hex, no stock colour classes), keyboard and screen reader checked, British English
- [ ] `/code-review` run and its findings answered
- [ ] `/security-review` run, if the change touches the security-critical list
