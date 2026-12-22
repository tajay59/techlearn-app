"""The MQTT pairs tutorials read (techlearn_common.live_topics, Security model
SD-2). tutorial-svc and mqtt-svc both use these, so a page tree means the same
pairs to the reader check and to the subscriber."""

import pytest

from techlearn_common.live_topics import pair, split, subscribable, tree_pairs


def test_every_live_block_shape_is_read():
    layout = [
        {"type": "mqtt_value", "props": {"brokerId": "b1", "topic": "lab/temp"}},
        {"type": "mqtt_gauge", "props": {"broker_id": "b1", "topic": "lab/humidity"}},
        {
            "type": "mqtt_chart",
            "props": {
                "brokerId": "b2",
                "topic": "plant/flow",
                "topics": [{"topic": "plant/pressure", "color": "#ff0000"}],
            },
        },
        {
            "type": "tabs",
            "props": {},
            "children": [
                {
                    "type": "sensor_feed",
                    "props": {"broker_id": "b3", "topics": ["a/1", "a/2"]},
                },
            ],
        },
    ]
    assert tree_pairs(layout) == {
        pair("b1", "lab/temp"),
        pair("b1", "lab/humidity"),
        pair("b2", "plant/flow"),
        pair("b2", "plant/pressure"),
        pair("b3", "a/1"),
        pair("b3", "a/2"),
    }


def test_incomplete_and_other_blocks_read_nothing():
    layout = [
        {"type": "mqtt_value", "props": {"topic": "no/broker"}},
        {"type": "mqtt_gauge", "props": {"brokerId": "b1"}},
        {
            "type": "mqtt_chart",
            "props": {"brokerId": "b1", "topics": [{"color": "#000000"}, 5, None]},
        },
        {"type": "paragraph", "props": {"brokerId": "b1", "topic": "not/live"}},
        "not a block",
    ]
    assert tree_pairs(layout) == set()


def test_a_pair_splits_back():
    assert split(pair("b1", "lab/temp")) == ("b1", "lab/temp")
    assert split(pair("b1", "a\x1fb")) == (
        "b1",
        "a\x1fb",
    )  # only the first separator counts
    for bad in ("", "no-separator", pair("", "t"), pair("b1", "")):
        assert split(bad) is None


@pytest.mark.parametrize(
    "topic", ["lab/temp", "a", "/leading/slash", "price/$", "ünïcode/topic"]
)
def test_exact_topics_may_be_subscribed(topic):
    assert subscribable(topic)


@pytest.mark.parametrize(
    "topic",
    [
        "$SYS/broker/clients/total",
        "#",
        "lab/#",
        "+",
        "lab/+/temp",
        "",
        "nul\x00byte",
        "x" * 65536,
        None,
        5,
    ],
)
def test_wildcards_and_bad_topics_may_not(topic):
    assert not subscribable(topic)
