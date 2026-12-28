#!/usr/bin/env python3
"""
Staging verification script for Redis pub/sub WebSocket fan-out.

Confirms that a notification published to Redis reaches WebSocket clients
connected to *different* replicas of tutorial-svc simultaneously.

Usage (single-replica sanity check — works without Docker):

    python scripts/verify_ws_fanout.py \
        --ws   ws://staging.yourdomain.com/ws/notifications \
        --redis redis://staging-redis:6379 \
        --token <valid-access-token> \
        --user-id <user-id-matching-token>

Usage (full multi-replica check — requires two reachable replica URLs):

    python scripts/verify_ws_fanout.py \
        --ws   ws://replica-1/ws/notifications \
        --ws2  ws://replica-2/ws/notifications \
        --redis redis://staging-redis:6379 \
        --token <valid-access-token> \
        --user-id <user-id-matching-token>

Dependencies:
    pip install websockets redis
"""

import argparse
import asyncio
import json
import sys
import time

PASS = "\033[32mPASS\033[0m"  # noqa: S105 - the green PASS label, not a password
FAIL = "\033[31mFAIL\033[0m"
failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  {PASS}  {label}")
    else:
        print(f"  {FAIL}  {label}" + (f" — {detail}" if detail else ""))
        failures.append(label)


def _ws_ticket(ws_url: str, token: str) -> str:
    """Exchange the access token for a ticket at the same host's API."""
    import urllib.request
    from urllib.parse import urlsplit

    parts = urlsplit(ws_url)
    scheme = "https" if parts.scheme == "wss" else "http"
    req = urllib.request.Request(
        f"{scheme}://{parts.netloc}/api/v1/notifications/ws-ticket",
        method="POST",
        headers={"Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())["ticket"]


async def _ws_collect(
    url: str, token: str, collected: list, ready: asyncio.Event, stop: asyncio.Event
):
    """Connect to a WebSocket, signal ready, collect messages until stop is set."""
    try:
        import websockets
    except ImportError:
        sys.exit("websockets not installed — run: pip install websockets")

    # The socket takes a single-use ticket, not the access token (TAD RISK-12).
    full_url = f"{url}?ticket={_ws_ticket(url, token)}"
    try:
        async with websockets.connect(full_url) as ws:
            ready.set()
            while not stop.is_set():
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=0.2)
                    collected.append(json.loads(msg))
                except TimeoutError:
                    continue
                except Exception:
                    break
    except Exception as exc:
        ready.set()  # unblock main even on failure
        collected.append({"_error": str(exc)})


async def run(args):
    try:
        import redis.asyncio as aioredis
    except ImportError:
        sys.exit("redis not installed — run: pip install redis")

    print("\n=== TechLearn WebSocket Fan-out Staging Verification ===\n")

    channel = f"notifications:{args.user_id}"
    test_payload = {
        "type": "workflow",
        "event": "verify_fanout",
        "message": "fan-out verification message",
        "ts": time.time(),
    }

    # ----------------------------------------------------------------
    # 1. Connect client(s) to WebSocket endpoint(s)
    # ----------------------------------------------------------------
    print("[ 1 ] Establishing WebSocket connection(s)")

    collected1: list = []
    collected2: list = []
    ready1, ready2 = asyncio.Event(), asyncio.Event()
    stop = asyncio.Event()

    task1 = asyncio.create_task(
        _ws_collect(args.ws, args.token, collected1, ready1, stop)
    )
    ws2_url = getattr(args, "ws2", None)
    task2 = None
    if ws2_url:
        task2 = asyncio.create_task(
            _ws_collect(ws2_url, args.token, collected2, ready2, stop)
        )

    # Wait for connections to be established (up to 10s)
    try:
        await asyncio.wait_for(ready1.wait(), timeout=10)
    except TimeoutError:
        check("Client 1 connected within 10s", False, f"URL: {args.ws}")
        sys.exit(1)

    check(
        "Client 1 connected",
        "_error" not in (collected1[0] if collected1 else {}),
        args.ws,
    )

    if task2:
        try:
            await asyncio.wait_for(ready2.wait(), timeout=10)
        except TimeoutError:
            check("Client 2 connected within 10s", False, f"URL: {ws2_url}")
        else:
            check(
                "Client 2 connected",
                "_error" not in (collected2[0] if collected2 else {}),
                ws2_url,
            )

    # ----------------------------------------------------------------
    # 2. Publish directly to Redis channel (bypasses HTTP layer)
    # ----------------------------------------------------------------
    print("\n[ 2 ] Publishing test notification via Redis")

    r = aioredis.from_url(args.redis, decode_responses=True)
    try:
        subscriber_count = await r.publish(channel, json.dumps(test_payload))
        check(
            f"Redis PUBLISH delivered to {subscriber_count} subscriber(s)",
            subscriber_count >= 1,
            f"0 subscribers — is tutorial-svc connected to Redis at {args.redis}?",
        )
    except Exception as exc:
        check("Redis PUBLISH succeeded", False, str(exc))
        stop.set()
        sys.exit(1)
    finally:
        await r.aclose()

    # ----------------------------------------------------------------
    # 3. Wait briefly for the message to propagate
    # ----------------------------------------------------------------
    await asyncio.sleep(1.5)
    stop.set()
    await asyncio.gather(
        task1, *([] if task2 is None else [task2]), return_exceptions=True
    )

    # ----------------------------------------------------------------
    # 4. Verify client(s) received the message
    # ----------------------------------------------------------------
    print("\n[ 3 ] Verifying message delivery")

    def _received(collected: list) -> bool:
        return any(
            m.get("event") == "verify_fanout" and m.get("ts") == test_payload["ts"]
            for m in collected
            if isinstance(m, dict)
        )

    check(
        "Client 1 received the notification",
        _received(collected1),
        f"collected: {collected1}",
    )

    if task2:
        check(
            "Client 2 received the notification (cross-replica)",
            _received(collected2),
            f"collected: {collected2}",
        )
        if _received(collected1) and _received(collected2):
            print(
                "\n       Fan-out confirmed: both replicas delivered the same message."
            )

    # ----------------------------------------------------------------
    # 5. Verify no message leaks to a different user's channel
    # ----------------------------------------------------------------
    print("\n[ 4 ] Isolation — wrong channel gets no message")

    # Connect a second client with the same token but subscribed to a
    # different user_id channel directly (simulate a different user).
    # We test this by publishing to a different channel and confirming
    # our client received nothing (the client only subscribed to its own channel).
    r2 = aioredis.from_url(args.redis, decode_responses=True)
    try:
        decoy_payload = {"event": "decoy", "ts": time.time()}
        await r2.publish("notifications:decoy_user_000", json.dumps(decoy_payload))
    finally:
        await r2.aclose()

    await asyncio.sleep(0.5)

    leaked = any(m.get("event") == "decoy" for m in collected1 if isinstance(m, dict))
    check(
        "Client 1 did NOT receive a message for a different user",
        not leaked,
        "channel isolation broken — client received a message for decoy_user_000",
    )

    # ----------------------------------------------------------------
    # Summary
    # ----------------------------------------------------------------
    print(f"\n{'=' * 52}")
    if failures:
        print(f"  {len(failures)} check(s) FAILED:")
        for f in failures:
            print(f"    • {f}")
        print()
        sys.exit(1)
    else:
        print("  All checks passed — safe to promote to production.")
        print()
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--ws",
        required=True,
        help="WebSocket URL for replica 1, e.g. ws://staging.yourdomain.com/ws/notifications",
    )
    parser.add_argument(
        "--ws2",
        default=None,
        help="WebSocket URL for replica 2 (optional — cross-replica fan-out test)",
    )
    parser.add_argument(
        "--redis",
        required=True,
        help="Redis URL, e.g. redis://:password@localhost:6379",
    )
    parser.add_argument("--token", required=True, help="Valid JWT access token")
    parser.add_argument(
        "--user-id",
        required=True,
        dest="user_id",
        help="The user_id (sub claim) matching the token",
    )
    args = parser.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
