"""Brokers must be on the public internet (Security SC-11).

A broker's address is typed by an admin, and mqtt-svc connects to it from
inside the server's Docker network. An address on a private, loopback,
link-local or other non-public network would let that setting reach the
server's own services instead of a broker. So every address a broker's host
name resolves to must be a public (global) one, checked when the broker is
saved, when it is tested, and before each connection the subscriber makes,
since what a name resolves to can change.

Development may allow private addresses, for a broker running in Docker or on
the local network: MQTT_ALLOW_PRIVATE_BROKERS=true (docker-compose.yml sets
it; docker-compose.prod.yml sets it to false).
"""

import asyncio
import ipaddress
import os
import socket


class BrokerAddressError(ValueError):
    """The broker's host is not at a public address, or can't be found."""


def private_brokers_allowed() -> bool:
    return os.environ.get("MQTT_ALLOW_PRIVATE_BROKERS", "false").strip().lower() in (
        "true",
        "1",
        "yes",
        "on",
    )


def _check_ip(address: str, host: str) -> None:
    ip = ipaddress.ip_address(address.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address):
        # An IPv4 address inside IPv6: ::ffff:10.0.0.1, or 6to4's 2002:0a00:0001::
        inner = ip.ipv4_mapped or ip.sixtofour
        if inner is not None:
            ip = inner
    if not ip.is_global or ip.is_multicast:
        # Names only the host: the address it resolved to is the server's
        # internal detail this check keeps to itself.
        raise BrokerAddressError(
            f"{host} isn't at a public internet address. Brokers must be reachable on the internet"
        )


async def check_broker_host(host: str, port: int) -> None:
    """Raises BrokerAddressError unless every address of host is public."""
    if private_brokers_allowed():
        return
    try:
        _check_ip(host, host)
        return
    except ValueError as exc:
        if isinstance(exc, BrokerAddressError):
            raise
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(
            host, port, type=socket.SOCK_STREAM
        )
    except (socket.gaierror, UnicodeError) as exc:
        raise BrokerAddressError(f"can't find the address of {host}") from exc
    if not infos:
        raise BrokerAddressError(f"can't find the address of {host}")
    for info in infos:
        _check_ip(info[4][0], host)
