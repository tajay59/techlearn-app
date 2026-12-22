"""Publish timestamped test messages to the load-test broker (load/README.md).

Each message's payload is {"t": <milliseconds since the epoch>, "seq": n}; cap1.js
subtracts t from the time the message reaches the browser's WebSocket (TRD PERF-7).
The publisher and k6 run on the same Docker host, so they share one clock.

Runs in the mqtt-svc image, which has aiomqtt:

    docker run --rm --network <stack network> -v "$PWD/load:/load:ro" \
        <mqtt-svc image> python /load/mqtt_publisher.py --topics 10 --rate 1 --seconds 420
"""

import argparse
import asyncio
import json
import time

import aiomqtt


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--host", default="loadbroker")
    p.add_argument("--port", type=int, default=1883)
    p.add_argument("--topics", type=int, default=10, help="topics load/test/0 .. N-1")
    p.add_argument(
        "--rate", type=float, default=1.0, help="messages a second on each topic"
    )
    p.add_argument("--seconds", type=int, default=420)
    a = p.parse_args()

    async with aiomqtt.Client(hostname=a.host, port=a.port) as client:
        seq, end = 0, time.monotonic() + a.seconds
        while time.monotonic() < end:
            tick = time.monotonic()
            for i in range(a.topics):
                payload = json.dumps({"t": int(time.time() * 1000), "seq": seq})
                await client.publish(f"load/test/{i}", payload, qos=0)
            seq += 1
            await asyncio.sleep(max(0.0, 1 / a.rate - (time.monotonic() - tick)))
        print(f"published {seq} rounds on {a.topics} topics")


asyncio.run(main())
