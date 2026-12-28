# ADR-0032: Merging a release deploys it; the server fetches it

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built; switched off until the owner turns it on |
| **Date** | 2026-12-28 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD OPS-5, AVL-4 |
| **Related** | Supersedes [ADR-0019](0019-manual-deploys.md). [ADR-0018](0018-build-once-promote-by-tag.md), [ADR-0020](0020-shared-host-slim-profile.md). `release.yml`, `deploy-watch.yml`, `scripts/deploy/auto-deploy.sh`, deployment.md |

## Context

[ADR-0019](0019-manual-deploys.md) chose deploys by hand, because the server is shared with other projects, a deploy key in GitHub would reach root on it, and someone should be watching. Since then `deploy.sh` does the whole deploy: checks, backup, switch, health check, log, and the way back. What was left for a person was to tag the commit, sign in to the server and start the script. The owner wants the merge of the release pull request to be enough.

## Options considered

1. **GitHub Actions deploys over SSH.** One place shows everything. GitHub then holds a key to a server that other projects share, and any workflow that can read the key can use it.
2. **A self-hosted runner on the server.** No key in GitHub, but a public repository's workflows would run on the server; GitHub itself advises against it.
3. **The server fetches.** A timer on the server looks for a new version tag and runs `deploy.sh`. GitHub holds nothing that opens the server.

## Decision

Option 3.

- **The go-ahead is the merge of a pull request titled `chore(release): vX.Y.Z`.** `release.yml` builds and tests its images as for any commit, then tags the images and the commit. No other merge deploys.
- **`techlearn-autodeploy.timer` looks every five minutes.** `auto-deploy.sh` takes the newest version tag that is on `main`, runs that release's `deploy.sh`, checks that the site serves the new commit (`/version.json`), and runs `verify_prod_readonly.sh`. If anything fails, it goes back to the version before. Each version is tried once; a deploy that stopped before changing anything, such as when the backup failed, is tried again for about an hour.
- **A release says that it may deploy by itself**: a bullet starting `- **Deploys by itself.**` under *Upgrade* in its changelog entry. Without it, the release is tagged and waits for a person. That is the safe side: a data script, a new line in `.env`, a new database user or a new major version of a data store needs one. Only the release pull request may add the bullet, because only there are all the release's Upgrade steps together; CI refuses it in `changelog.d/`.
- **`deploy-watch.yml` waits for the new commit on the live site** and runs the read-only checks from outside. If it doesn't arrive, that run fails and GitHub e-mails the owner. This also covers a server that is off or whose timer has stopped, which the server couldn't report itself.
- **It is off unless both ends say on**: the repository variable `AUTO_DEPLOY`, and `AUTO_DEPLOY=on` in `/etc/techlearn-deploy/auto.env`. A file `paused` beside that one stops it at once.

## Consequences

- **Whoever can merge to `main` or push a version tag can change what runs as root on the server.** The GitHub account becomes as sensitive as the server's own login: two-factor sign-in, `main`'s checks enforced for administrators too, and version tags that can't be moved or deleted. A moved tag also stops the server's fetch.
- Claude Code no longer merges release pull requests: the merge is the deploy, and the owner deploys.
- Releases arrive about an hour after the merge, when the owner may not be watching. The checks, the way back and the e-mail stand in for that; faults the checks don't see are still found by people.
- **The manual pass moves before the merge.** Until now it was done on the release's own images, between the merge and the deploy. For a release that deploys by itself it is done on a local build of the release pull request; the release run then repeats every automatic check on the published images. A release that should have the pass on its published images goes without the bullet.
- Going back is safe only while schema changes stay additive (CLAUDE.md, "Deployment"). A release that breaks this must not carry the bullet.
- Deploying by hand works as before, and is the way for every release that waits. The two never run together (one lock), and a version a person has taken back isn't deployed again by itself.
