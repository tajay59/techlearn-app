# pyright: strict
"""How a service signs in to Kafka (ADR-0032)."""

from __future__ import annotations

from typing import TypedDict


class Connection(TypedDict, total=False):
    bootstrap_servers: str
    security_protocol: str
    sasl_mechanism: str
    sasl_plain_username: str
    sasl_plain_password: str


def connection(
    bootstrap_servers: str, username: str = "", password: str = ""
) -> Connection:
    """The options that aiokafka's producer, consumer and admin client share.

    Without a user name there is no sign-in: tests use a stand-in for Kafka."""
    if not username:
        return {"bootstrap_servers": bootstrap_servers}
    return {
        "bootstrap_servers": bootstrap_servers,
        "security_protocol": "SASL_PLAINTEXT",
        "sasl_mechanism": "SCRAM-SHA-512",
        "sasl_plain_username": username,
        "sasl_plain_password": password,
    }
