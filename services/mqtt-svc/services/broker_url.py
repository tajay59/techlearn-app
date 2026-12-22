"""Broker addresses: mqtt://host[:port], or mqtts://host[:port] for TLS.

mqtts:// used to be parsed but connected without TLS, which failed and sent the
broker's username and password unencrypted (TAD RISK-10). It now gets a TLS
connection that verifies the broker's certificate against the system CAs.
"""

import ssl
from urllib.parse import urlsplit

_HELP = "Broker URL must look like mqtt://host:1883 or mqtts://host:8883"


def connection_args(url: str) -> dict:
    """Keyword arguments for aiomqtt.Client: hostname, port and, for mqtts, TLS."""
    try:
        parts = urlsplit((url or "").strip())
        port = parts.port
    except ValueError as exc:
        raise ValueError(_HELP) from exc
    if parts.scheme not in ("mqtt", "mqtts") or not parts.hostname:
        raise ValueError(_HELP)
    tls = parts.scheme == "mqtts"
    args: dict = {"hostname": parts.hostname, "port": port or (8883 if tls else 1883)}
    if tls:
        args["tls_context"] = ssl.create_default_context()
    return args
