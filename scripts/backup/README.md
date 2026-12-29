# Backups

`techlearn-backup.sh` runs every night on the production server
(`techlearn-backup.timer`, about 03:15 server time), and `deploy.sh` runs it
before every deploy. Each run writes a folder under `/var/backups/techlearn/`:

| File | What |
|---|---|
| `mongo.archive.gz.age` | `mongodump` of the `techlearn` database |
| `media.tar.gz.age` | the `assets` and `videos` volumes |
| `env.age` | the server's `.env`; `FERNET_KEY` in it is needed to read stored broker passwords, and `MFA_ENCRYPTION_KEY` to read authenticator-app secrets: without it nobody with two-step sign-in can sign in |
| `SHA256SUMS`, `COMMIT` | checksums of the encrypted files; the commit that was checked out |

Kept are the newest run of each of the last 7 days that have one, and the 2
newest runs: at most 8. So a day of deploys doesn't push out the nights before
it. A day is the UTC date in the run's name.

Every file is encrypted with [age](https://age-encryption.org) to the public
keys in `/etc/techlearn-backup/recipients.txt`. The private key is not on the
server. Keep it, and a copy of it somewhere safe: without it no backup can be
read.

These copies sit on the same disk as the data, so they protect against
mistakes and corruption, not against losing the server. Copies leave the
server by being pulled, by your PC and later a NAS: see
[Off-site copies](#off-site-copies). The server holds no credentials for
either.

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
`KEEP_DAYS=14` or `MIN_FREE_GB=20` (`KEEP_NEWEST` is the number of newest runs
kept besides). The run refuses to start when the media copy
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

A restore also brings back everyone's two-step sign-in as it was at the
backup: an app set up since then is gone (that person sets one up again at
the next sign-in, or uses the old one), and recovery codes used since then work
again. Tell the people concerned to make new recovery codes on their profile.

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

## Off-site copies

A read-only account, `techlearn-pull`, lets other machines copy the
encrypted runs over SFTP and do nothing else: no shell, no forwarding, no
writing, nothing outside `/var/backups/techlearn`, keys only, and each key
only from the addresses it names. `techlearn-backup.sh` makes each complete
run readable to the account's group; a run still being written is never
visible to it.

| Script | Runs on | Keeps |
|---|---|---|
| `pull-backups.ps1` | Your Windows PC, daily and at logon | What the server keeps: the newest run of each of the last 7 days, and the 2 newest runs |
| `pull-backups.sh` | A NAS or any Linux machine, every night | The newest run of each of the last 7 days, 4 weeks and 6 months |

Both copy only the runs they will keep, check every file against the run's
`SHA256SUMS` before giving the copy its name, remove old copies only when
every copy that time checked out, and fail when the newest copy is too old
(72 hours on the PC, 36 on the NAS). The copies stay encrypted: neither
machine needs the backup key.

### The account (once, as root on the server)

```sh
useradd --system --user-group --no-create-home --home-dir / --shell /usr/sbin/nologin techlearn-pull
usermod -p '*' techlearn-pull        # no password, but not locked: keys work
chown root:techlearn-pull /var/backups/techlearn && chmod 750 /var/backups/techlearn
chgrp -R techlearn-pull /var/backups/techlearn/20* && chmod -R g+rX /var/backups/techlearn/20*   # runs made before
install -m 644 /dev/null /etc/ssh/techlearn-pull_authorized_keys
cp /opt/techlearn/scripts/backup/sshd-techlearn-pull.conf /etc/ssh/sshd_config.d/50-techlearn-pull.conf
sshd -t && systemctl reload ssh
```

`sshd` refuses the account if `/var/backups/techlearn` or a folder above it
is writable by anyone but root, so leave those rights as they are.

Add one line per machine to `/etc/ssh/techlearn-pull_authorized_keys`, its
public key with `restrict` and the addresses it may connect from. For a
machine on the tailnet:

```
restrict,from="100.64.0.0/10" ssh-ed25519 AAAA... pc
```

### Your Windows PC

```powershell
ssh-keygen -t ed25519 -f $HOME\.ssh\techlearn_pull -N '""'   # add the .pub line on the server
# Once, to check the server's key and remember it:
sftp -i $HOME\.ssh\techlearn_pull -o StrictHostKeyChecking=accept-new techlearn-pull@<server>
# The ping URL of the "off-site (PC)" check (or an Uptime Kuma push address, see below), kept out of the task's command line:
Set-Content $HOME\.ssh\techlearn_pull_ping.txt '<ping URL>'
$a = New-ScheduledTaskAction -Execute powershell.exe -Argument ('-NoProfile -ExecutionPolicy Bypass -File "C:\path\to\scripts\backup\pull-backups.ps1" ' +
  "-From techlearn-pull@<server> -Dest D:\TechLearnBackups -Key $HOME\.ssh\techlearn_pull -PingUrlFile $HOME\.ssh\techlearn_pull_ping.txt")
$t = @((New-ScheduledTaskTrigger -Daily -At 9am), (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME))
$t[1].Delay = 'PT3M'   # after logon the network needs a moment
Register-ScheduledTask -TaskName 'TechLearn backup pull' -Action $a -Trigger $t `
  -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries)
Start-ScheduledTask 'TechLearn backup pull'
```

Without the two battery settings, Windows doesn't start the task while a
laptop runs on its battery. With `-MaxAgeHours 30`, a night without a backup
counts as a fault the next day, not after 3 days.

### A NAS or a Linux machine

Put the settings in a file only its owner can read, such as
`/etc/techlearn-pull.conf` (`chmod 600`); `pull-backups.sh` explains each:

```sh
PULL_FROM=techlearn-pull@<server>
DEST=/volume1/backups/techlearn
PULL_KEY=/root/.ssh/techlearn_pull
HC_PING_URL=<the ping URL of the "off-site (NAS)" check>
```

Accept the server's key once (`sftp -i /root/.ssh/techlearn_pull techlearn-pull@<server>`),
then run it every night after the server's backup, for example from cron:
`30 5 * * * /path/to/pull-backups.sh /etc/techlearn-pull.conf >> /var/log/techlearn-pull.log 2>&1`.
It needs bash, `sftp`, `sha256sum`, `awk` and `curl`.

Once the NAS has pulled for a week without a miss, the server needs to keep
only 2 nights: `KEEP_DAYS=2` in `/etc/techlearn-backup/backup.env`.

## Healthchecks.io and the disk check

Healthchecks.io alerts when an expected ping doesn't arrive, or when a
script reports a failure. Create these checks, then put the server's two
ping URLs in `/etc/techlearn-backup/healthchecks.env` (`chmod 600`) as
`HC_BACKUP_URL=...` and `HC_DISK_URL=...`. A ping URL is a secret: anyone
with it can report "all good".

| Check | Pinged by | Period, grace |
|---|---|---|
| backup | `techlearn-backup.sh`: at the start, then success or failure with the reason | 1 day, 2 hours |
| disk | `techlearn-diskcheck.sh`, hourly: success while every disk is under 80% full, failure above | 1 hour, 1 hour |
| off-site (PC) | `pull-backups.ps1` | 1 day, 2 days |
| off-site (NAS) | `pull-backups.sh` | 1 day, 2 hours |

Where Uptime Kuma runs on the PC that pulls, a **Push** monitor in it can take
the place of "off-site (PC)": put its push address in the ping file. Give it a
heartbeat interval of 172800 seconds (2 days), 1 retry and a retry interval of
3600 seconds. `pull-backups.ps1` reports each good copy and each fault, and
Uptime Kuma alerts after two faults in a row. A laptop is often without a
connection, so not reaching the server counts as a fault only once the newest
copy on the PC is older than `-MaxAgeHours`. The 2 days are for a task that no
longer runs at all: Uptime Kuma counts them again each time it starts, so a PC
that restarts more often than that doesn't get this last alert.

The disk check, once, as root on the server:

```sh
cp /opt/techlearn/scripts/backup/techlearn-diskcheck.{service,timer} /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now techlearn-diskcheck.timer
systemctl start techlearn-diskcheck.service && journalctl -u techlearn-diskcheck.service -n 5
```
