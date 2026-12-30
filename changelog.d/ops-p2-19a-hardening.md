### Changed

- Every container runs with fewer rights: it can't write to its own file system, holds no Linux capabilities except the few that nginx and asset-svc need, and can't gain new ones. MongoDB, Redis and Mosquitto run as their own user from the start. The passing copies of large uploads go to three new volumes, `nginx_cache`, `kong_tmp` and `asset_tmp`; they hold nothing to keep or back up.
- Kong no longer sends usage statistics to its makers (`KONG_ANONYMOUS_REPORTS: "off"`).

### Upgrade

- A file can no longer be made or changed inside a running container, except in `/tmp`. To run a script there, send it in: `docker compose exec -T tutorial-svc python - < script.py`.
