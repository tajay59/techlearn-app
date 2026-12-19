# Load tests

k6 scenarios for the speed and capacity targets in the [TRD](../docs/TRD.md) (PERF-3 to PERF-7, CAP-1, CAP-2), as planned in [Test Strategy](../docs/TEST_STRATEGY.md) section 4.6 (TD-4). Results go in Performance and Security Test Reports.

k6 is AGPL-3.0. It runs in Docker beside the stack and is never shipped, which [Contributing](../docs/CONTRIBUTING.md) CD-4 allows.

**Never point these at production.** They write thousands of documents and are meant to push the stack until it fails. Run them against a throwaway local stack, or against the own server before it goes live (Infrastructure section 9.1).

## Files

| File | What it does | Target |
|---|---|---|
| `seed.py` | Adds 10,000 published tutorials with page trees and search text, 20 authors with drafts, 200 students, 20,000 past progress records and a test broker. Prints tokens and IDs for k6 | CAP-2 |
| `read.js` | Readers without an account open the home page, the tutorial list and tutorials, at a fixed number of page views a second | PERF-3, PERF-6 |
| `search.js` | Searches with common words, rare words and pairs | PERF-5 |
| `write.js` | Authors autosave page trees every 5 s while holding the lock; students post progress every 15 s | PERF-4 |
| `cap1.js` | 500 readers, each with an open `/ws/mqtt` socket, plus their page views (one a minute each), while `mqtt_publisher.py` publishes | CAP-1, PERF-7 |
| `mqtt_publisher.py` | Publishes timestamped messages on `load/test/0` to `load/test/9`, one a second each | PERF-7 |
| `compose.shared-server.yml` | Puts every container on the same 4 CPUs, like the shared server | CAP-4 |
| `lib/common.js` | Page views as the SPA makes them, per-reader addresses, thresholds | |

Each simulated reader sends its own address in `X-Forwarded-For` (from `100.64.0.0/10`). nginx trusts only private ranges, so Kong's per-client rate limits count each reader separately, as they would on the real site.

## Running them

From a clean checkout of the release, with no `.env` (as for the stack smoke test). `$LOAD` is this folder and `$OUT` is a folder outside git for the seed and results.

1. **Start the stack and keep it.** `KEEP_STACK=1 scripts/ci/stack-smoke-test.sh build`. The seed copies the shape of the users and the tutorial this creates.
2. **Hold it to the shared server's limits** (skip for the own server's default profile):

   ```sh
   EDGE_BIND=127.0.0.1:80 docker compose -f docker-compose.yml -f docker-compose.prod.yml \
     -f docker-compose.shared-host.yml -f $LOAD/compose.shared-server.yml up -d --no-build --wait
   ```

3. **Give the stack the server's memory ceiling.** On the server, `techlearn.slice` allows 1,800 MiB of RAM and 1 GiB of swap. Locally (Docker Desktop, cgroup v2):

   ```sh
   docker run --rm --privileged --cgroupns=host -v /sys/fs/cgroup:/sys/fs/cgroup alpine sh -c \
     'cd /sys/fs/cgroup/techlearn.slice && echo 1887436800 > memory.max && echo 1073741824 > memory.swap.max'
   ```

   `memory.events` in the same folder counts how often the ceiling was hit (`max`) and how many processes the kernel killed (`oom_kill`). Read it before and after each run.
4. **Start the test broker and seed:**

   ```sh
   printf 'listener 1883\nallow_anonymous true\n' > $OUT/loadbroker.conf
   docker run -d --name loadbroker --network <project>_techlearn \
     -v $OUT/loadbroker.conf:/mosquitto/config/mosquitto.conf:ro eclipse-mosquitto:2
   docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -T tutorial-svc \
     python - < $LOAD/seed.py > $OUT/seed.json
   ```

5. **Upload one image** as a seeded author (any token from `drafts` in `seed.json`) with `POST /api/v1/assets`, and note its `/media/<id>` path for `MEDIA`.
6. **Warm up, then run.** Run `read.js` at `RATE=3` for a minute first: a stack that has just started (or been seeded) has empty caches, and its first minute isn't what readers usually see. Then:

   ```sh
   k6() { docker run --rm --network <project>_techlearn --cpuset-cpus 4-15 \
     -v $LOAD:/load:ro -v $OUT:/data -e SEED=/data/seed.json -e MEDIA=/media/<id> "$@"; }
   k6 -e RATE=10 -e DURATION=2m grafana/k6:1.3.0 run /load/read.js
   k6 -e RATE=5 grafana/k6:1.3.0 run /load/search.js
   k6 grafana/k6:1.3.0 run /load/write.js
   docker run -d --rm --network <project>_techlearn -v $LOAD:/load:ro --entrypoint python \
     <mqtt-svc image> /load/mqtt_publisher.py --seconds 400
   k6 grafana/k6:1.3.0 run /load/cap1.js
   ```

   `--cpuset-cpus 4-15` keeps k6 off the 4 CPUs the stack uses. Add `--out csv=/data/<name>.csv` to break the results down by request.

7. **Tear down:** `docker rm -f loadbroker`, then `docker compose ... down -v` and delete the generated `.env`.

## Reading the results

- `http_req_duration{kind:api}` is PERF-3's measure: API requests through nginx and Kong. `kind:static` is the SPA's HTML and `kind:media` is `/media`.
- `server_errors` is the share of 5xx (PERF-6). The silent refresh's 401 and any 429 don't count; `rate_limited` counts the 429s.
- `mqtt_delivery_ms` is the time from publishing to the browser's socket (PERF-7). The first message on each socket is the cached latest value and isn't counted.
- k6 exits with code 99 when a threshold fails. Record the numbers anyway: the report compares them with the previous run.
