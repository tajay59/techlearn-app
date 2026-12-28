### Changed

- Each service, the video worker and Kong sign in to Redis as a user of their own, with the keys and commands they need ([ADR-0032](docs/adr/0032-a-user-for-each-service-on-redis-and-kafka.md)). `redis-cli` needs a password too.
- Every deploy starts Kong and both Redis containers again, so they always run with the files of the new version. Until now a change to `kong/kong.yml` alone needed a restart by hand.

### Upgrade

- **Before the deploy**, on the server, make the new passwords in `.env`. This prints names only, and can be run again:

  ```
  cd /opt/techlearn && git fetch -q --tags origin
  git show origin/main:scripts/ops/gen-service-passwords.sh > /tmp/gen-service-passwords.sh
  bash /tmp/gen-service-passwords.sh .env && rm /tmp/gen-service-passwords.sh
  grep -c '^REDIS_PASSWORD_[A-Z_]*=.\{48\}$' .env   # 9
  ```

  Without them `deploy.sh` stops before it changes anything.
- **On a rollback** to an earlier version, nothing needs undoing: it doesn't use the passwords, and Redis keeps its data. Leave the lines in `.env` for the next deploy.
- Development: run `scripts/ops/gen-service-passwords.sh .env` once, then `docker compose up -d`.
