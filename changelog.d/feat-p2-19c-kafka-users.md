### Changed

- Each service signs in to Kafka as a user of its own ([ADR-0032](docs/adr/0032-a-user-for-each-service-on-redis-and-kafka.md)). Kafka makes the users at its first start with the new version, on the data it has: topics, offsets and waiting events stay. Its tools go through a second port, inside the container only: `docker compose exec kafka kafka-topics --bootstrap-server 127.0.0.1:9094 --list`.

### Upgrade

- **Before the deploy**, on the server, make the new passwords in `.env`, with the script that also makes those for Redis (above). After it, this prints 7:

  ```
  grep -c '^KAFKA_PASSWORD_[A-Z_]*=.\{48\}$' .env
  ```

  Without them `deploy.sh` stops before it changes anything.
- The first start of Kafka takes about half a minute longer than usual, and the services wait for it.
- **On a rollback** to an earlier version, nothing needs undoing: that version's Kafka starts without sign-in on the same data, and the users stay in it for the next deploy. Leave the lines in `.env`.
- Development: run `scripts/ops/gen-service-passwords.sh .env` once, then `docker compose up -d --build`.
