### Added

- MongoDB checks the shape of the documents in each collection, and for now only warns in its log about one that doesn't fit. A later release will refuse it. `scripts/data/check_documents.py` lists the documents in a database that don't fit; it only reads.

### Upgrade

- After `git pull` and before the deploy, give each service the right to set the schemas of its own collections. This can be run again:

  ```
  docker compose exec mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin /docker-entrypoint-initdb.d/10-service-users.js'
  ```

  After a deploy, restart the services too. Without it everything works, but MongoDB checks nothing in collections that exist already.
- After the deploy, run `docker exec -i techlearn-tutorial-svc python - < scripts/data/check_documents.py`, and keep what it lists: those documents must be mended before a later release refuses them.
