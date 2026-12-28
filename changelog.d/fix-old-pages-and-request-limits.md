### Upgrade

- A page to save may be 2 MB from now on, any other request 1 MB, and uploads keep their limits. To see whether a stored page is larger, run this from `/opt/techlearn` before the deploy; it only reads, and should print nothing:

  ```sh
  docker exec techlearn-mongodb sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin techlearn --eval "db.versions.aggregate([{ \$project: { tutorial_id: 1, version_number: 1, bytes: { \$bsonSize: \"\$page_tree\" } } }, { \$match: { bytes: { \$gt: 1800000 } } }]).forEach(v => print(v.tutorial_id, v.version_number, v.bytes))"'
  ```

### Changed

- A request's body may be at most 1 MB, and a page to save 2 MB. A larger one gets a 413 with a sentence that says so, before a service reads it. Uploads keep the limits of their kind of file.

### Fixed

- Opening a page made with an older version number in the builder no longer empties its accordions or loses its pictures' and videos' addresses. Opening a page that was saved like that puts its pictures, videos and code blocks right; publish it again for readers to see it. Pages that readers see were never changed by opening them.
