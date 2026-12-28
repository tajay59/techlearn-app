### Upgrade

- `deploy.sh` now restarts Kong or Mosquitto itself when its settings file changed, so no separate `docker compose restart kong` is needed after a deploy with this version's script.
- Automatic deploys are off, and this version changes nothing until they are turned on, at GitHub and on the server (docs/deployment.md, "Automatic deploys").

### Added

- Merging a release pull request can deploy the release: GitHub tags it once its images have passed their tests, and the server fetches it, deploys it, checks the site and goes back to the version before if a check fails. GitHub gets no access to the server. A release does this only when its *Upgrade* section says it deploys by itself; the others wait for a person. ([ADR-0032](docs/adr/0032-deploy-on-merge-pulled-by-the-server.md))
- The *Deploy watch* workflow says when a release is live, after read-only checks from outside, and fails when it doesn't arrive.
- `/version.json` on the site names the commit it was built from.
