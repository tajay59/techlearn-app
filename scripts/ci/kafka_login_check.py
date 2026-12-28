#!/usr/bin/env python3
"""Kafka lets in a service with its own password, and nobody without one
(ADR-0032). Runs inside a service's container, which has the password and the
Kafka client:

    docker compose exec -T auth-svc python - < scripts/ci/kafka_login_check.py
"""

import asyncio
import logging
import os
import sys

from aiokafka import AIOKafkaProducer

from techlearn_common.kafka import connection

SERVER = os.environ["KAFKA_BOOTSTRAP_SERVERS"]
USER, PASSWORD = os.environ["KAFKA_USERNAME"], os.environ["KAFKA_PASSWORD"]


async def let_in(*login: str) -> bool:
    producer = AIOKafkaProducer(**connection(SERVER, *login), request_timeout_ms=5000)
    try:
        await asyncio.wait_for(producer.start(), 10)
    except Exception:
        return False
    finally:
        await producer.stop()
    return True


async def main() -> None:
    logging.disable(logging.CRITICAL)  # the refusals are expected
    if not await let_in(USER, PASSWORD):
        sys.exit(f"Kafka refuses {USER} with its own password")
    if await let_in():
        sys.exit("Kafka lets in a client that doesn't sign in")
    if await let_in(USER, "not the password"):
        sys.exit(f"Kafka lets in {USER} with a wrong password")


asyncio.run(main())
