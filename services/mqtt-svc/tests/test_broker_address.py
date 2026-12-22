"""Brokers only at public addresses (Security SC-11)."""

import asyncio
import socket

import pytest
from fastapi import HTTPException

from services import broker_address
from services.broker_address import BrokerAddressError, check_broker_host

REFUSED_IPS = [
    "127.0.0.1",
    "10.1.2.3",
    "172.17.0.2",
    "172.31.255.254",
    "192.168.1.10",
    "169.254.169.254",
    "100.64.0.1",
    "0.0.0.0",
    "224.0.0.251",
    "255.255.255.255",
    "198.18.0.1",
    "::1",
    "fe80::1",
    "fd00::5",
    "::ffff:10.0.0.1",
    "::ffff:127.0.0.1",
    "2002:0a00:0001::1",
    "::",
]
PUBLIC_IPS = ["8.8.8.8", "1.1.1.1", "35.157.0.1", "2001:4860:4860::8888"]


def run(coro):
    return asyncio.run(coro)


@pytest.mark.parametrize("ip", REFUSED_IPS)
def test_private_and_special_addresses_are_refused(ip):
    with pytest.raises(BrokerAddressError):
        run(check_broker_host(ip, 1883))


@pytest.mark.parametrize("ip", PUBLIC_IPS)
def test_public_addresses_pass(ip):
    run(check_broker_host(ip, 1883))


def _fake_resolver(monkeypatch, answers):
    async def getaddrinfo(self, host, port, **kw):
        if host not in answers:
            raise socket.gaierror("not found")
        return [
            (
                socket.AF_INET6 if ":" in a else socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                (a, port),
            )
            for a in answers[host]
        ]

    monkeypatch.setattr(asyncio.BaseEventLoop, "getaddrinfo", getaddrinfo)


def test_names_are_checked_by_every_address(monkeypatch):
    _fake_resolver(
        monkeypatch,
        {
            "broker.example": ["35.157.0.1", "2001:4860:4860::8888"],
            "mixed.example": ["35.157.0.1", "10.0.0.7"],
            "redis": ["172.18.0.4"],
        },
    )
    run(check_broker_host("broker.example", 1883))
    for host in ("mixed.example", "redis"):
        with pytest.raises(
            BrokerAddressError, match="isn't at a public internet address"
        ) as exc:
            run(check_broker_host(host, 1883))
        assert "10.0.0.7" not in str(exc.value) and "172.18" not in str(exc.value)
    with pytest.raises(BrokerAddressError, match="can't find"):
        run(check_broker_host("nowhere.example", 1883))


def test_development_may_allow_private_brokers(monkeypatch):
    monkeypatch.setenv("MQTT_ALLOW_PRIVATE_BROKERS", "true")
    run(check_broker_host("10.0.0.7", 1883))
    run(check_broker_host("mosquitto", 1883))  # not even resolved
    monkeypatch.setenv("MQTT_ALLOW_PRIVATE_BROKERS", "false")
    with pytest.raises(BrokerAddressError):
        run(check_broker_host("10.0.0.7", 1883))


def test_routes_refuse_a_private_broker_with_422(monkeypatch):
    from routers import brokers

    _fake_resolver(
        monkeypatch, {"redis": ["172.18.0.4"], "broker.example": ["35.157.0.1"]}
    )

    class Brokers:
        inserted = None

        async def insert_one(self, doc):
            Brokers.inserted = doc

            class R:
                inserted_id = "0" * 24

            return R()

    class DB:
        mqtt_brokers = Brokers()

    admin = ("6b261df14b3c595b3ab2b485", "admin")
    body = brokers.BrokerCreate(name="internal", url="mqtt://redis:6379")
    with pytest.raises(HTTPException) as exc:
        run(brokers.create_broker(body, admin, DB()))
    assert exc.value.status_code == 422 and Brokers.inserted is None

    update = brokers.BrokerUpdate(url="mqtt://169.254.169.254:80")
    with pytest.raises(HTTPException) as exc:
        run(brokers.update_broker("6b261df14b3c595b3ab2b485", update, admin, DB()))
    assert exc.value.status_code == 422

    run(
        brokers.create_broker(
            brokers.BrokerCreate(name="ok", url="mqtts://broker.example:8883"),
            admin,
            DB(),
        )
    )
    assert Brokers.inserted["url"] == "mqtts://broker.example:8883"


def test_subscriber_never_connects_to_a_private_address(monkeypatch):
    from services import subscriber

    _fake_resolver(monkeypatch, {"sneaky.example": ["127.0.0.1"]})
    states, slept = {}, []

    class Redis:
        async def set(self, key, value, ex=None):
            states[key] = value

    class NoClient:
        def __init__(self, **kw):
            raise AssertionError("connected to a refused broker")

    async def sleep(seconds):
        slept.append(seconds)
        subscriber._running = False

    monkeypatch.setattr(subscriber, "get_redis", lambda: Redis())
    monkeypatch.setattr(subscriber.aiomqtt, "Client", NoClient)
    monkeypatch.setattr(subscriber.asyncio, "sleep", sleep)
    monkeypatch.setattr(subscriber, "_running", True)
    run(subscriber._subscribe("b1", {"url": "mqtt://sneaky.example:1883"}))
    assert states == {"mqtt:bridge:b1:state": "refused_address"}
    assert slept == [60]


def test_flag_reads_common_spellings(monkeypatch):
    for value, want in (
        ("true", True),
        ("1", True),
        ("YES", True),
        ("false", False),
        ("", False),
    ):
        monkeypatch.setenv("MQTT_ALLOW_PRIVATE_BROKERS", value)
        assert broker_address.private_brokers_allowed() is want
