# Backups

`techlearn-backup.sh` runs every night on the production server
(`techlearn-backup.timer`, about 03:15 server time). Each run writes a folder
under `/var/backups/techlearn/` and the newest 7 are kept:

| File | What |
|---|---|
| `mongo.archive.gz.age` | `mongodump` of the `techlearn` database |
| `media.tar.gz.age` | the `assets` and `videos` volumes |
| `env.age` | the server's `.env`; `FERNET_KEY` in it is needed to read stored broker passwords |
| `SHA256SUMS`, `COMMIT` | checksums of the encrypted files; the commit that was checked out |

Every file is encrypted with [age](https://age-encryption.org) to the public
keys in `/etc/techlearn-backup/recipients.txt`. The private key is not on the
server. Keep it, and a copy of it somewhere safe: without it no backup can be
read.

These copies sit on the same disk as the data, so they protect against
mistakes and corruption, not against losing the server. Copying them off the
server (the NAS pull in the TRD) is still to do.

## Install (once, as root on the server)

```sh
apt-get install -y age
mkdir -p /etc/techlearn-backup && chmod 700 /etc/techlearn-backup
# One public key per line: an age key (age1…) or an ssh-ed25519 key.
nano /etc/techlearn-backup/recipients.txt
cp /opt/techlearn/scripts/backup/techlearn-backup.{service,timer} /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now techlearn-backup.timer
systemctl start techlearn-backup.service      # first run now
journalctl -u techlearn-backup.service -n 20  # check it
```

Settings can be overridden in `/etc/techlearn-backup/backup.env`, for example
`KEEP=14` or `MIN_FREE_GB=20`. The run refuses to start when the media copy
would leave less than `MIN_FREE_GB` (default 10) free.

## Restore

Decrypt where the private key is, and stream the result to the server. The
plain data never touches the server's disk. From your own machine:

```sh
B=/var/backups/techlearn/20261215T031500Z      # the run to restore
KEY=~/.ssh/techlearn_backup                    # the private key

# MongoDB: replaces the techlearn database's collections with the backup's.
ssh kw-server "cat $B/mongo.archive.gz.age" \
  | age --decrypt -i "$KEY" \
  | ssh kw-server 'docker exec -i techlearn-mongodb sh -c '\''exec mongorestore --archive --gzip --drop \
      -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin'\'''

# Media: unpacks over the current files.
IMG=$(ssh kw-server "docker inspect -f '{{.Config.Image}}' techlearn-asset-svc")
ssh kw-server "cat $B/media.tar.gz.age" \
  | age --decrypt -i "$KEY" \
  | ssh kw-server "docker run --rm -i --network none --volumes-from techlearn-asset-svc --entrypoint tar $IMG -C /var/techlearn -xzf -"

# .env: decrypt to read it; copy values back by hand.
ssh kw-server "cat $B/env.age" | age --decrypt -i "$KEY"
```

After a MongoDB restore, run the per-service user script again
(`mongo/init/10-service-users.js`, see docs/deployment.md), then restart the
services: `docker compose restart`.

To check a backup without touching production, restore it into a throwaway
container of the MongoDB version production runs, on your own machine, and
compare what came back with production's own counts:

```sh
IMG=$(ssh kw-server "docker inspect -f '{{.Config.Image}}' techlearn-mongodb")
docker run -d --rm --name restore-test "$IMG" && sleep 5
ssh kw-server "cat $B/mongo.archive.gz.age" | age --decrypt -i "$KEY" \
  | docker exec -i restore-test mongorestore --archive --gzip 2>&1 | tail -1
docker exec restore-test mongosh --quiet techlearn \
  --eval 'db.getCollectionNames().sort().forEach(c => print(c, db[c].countDocuments()))'
ssh kw-server 'docker exec techlearn-mongodb sh -c '\''exec mongosh --quiet techlearn \
    -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
    --eval "db.getCollectionNames().sort().forEach(c => print(c, db[c].countDocuments()))"'\'''
docker stop restore-test
```

(`mongorestore --dryRun` alone doesn't work: it still needs a server to
connect to.)
