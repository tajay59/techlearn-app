"""Which MQTT broker and topic pairs tutorials read (Security model SD-2).

Shared by tutorial-svc, which lets readers see only the pairs published
tutorials use, and mqtt-svc, which subscribes only to the pairs in use instead
of every topic (`#`). No extra is needed: this is plain Python.

The two services also meet in the cache Redis, through the keys below:

- REV_KEY: a counter tutorial-svc raises when the pairs in use may have changed
  (a save, a restore, publish, unpublish, delete). mqtt-svc rebuilds its list
  when it sees a new value, and every few minutes anyway.
- REQUESTED_KEY: a sorted set of pairs an author, editor or admin opened in
  /ws/mqtt, scored by the time in seconds. mqtt-svc subscribes to those for
  REQUESTED_TTL seconds as well, so a block's topic shows values in the builder
  before the tutorial is saved.
"""

from __future__ import annotations

# How long the latest value of a topic is kept. tutorial-svc reads from the time
# left when the value came, so mqtt-svc must set every value with exactly this.
LATEST_SECONDS = 3600
REV_KEY = "mqtt:topics:rev"
REQUESTED_KEY = "mqtt:topics:requested"
REQUESTED_TTL = 6 * 3600  # seconds

# Live-data block types and how they name their broker and topics
# (frontend ViewerBlock.vue).
LIVE_BLOCKS = {"mqtt_value", "mqtt_gauge", "mqtt_chart", "sensor_feed"}

SEP = "\x1f"  # between broker ID and topic; can't appear in either
MAX_TOPIC_BYTES = 65535  # MQTT's limit on a topic name


def pair(broker_id: str, topic: str) -> str:
    return f"{broker_id}{SEP}{topic}"


def split(value: str) -> tuple[str, str] | None:
    """A pair back into (broker ID, topic); None if it isn't one."""
    broker_id, sep, topic = value.partition(SEP)
    return (broker_id, topic) if sep and broker_id and topic else None


def tree_pairs(layout: list) -> set[str]:
    """Every broker and topic pair the live-data blocks of a page tree read,
    children included."""
    found: set[str] = set()
    for block in layout or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") in LIVE_BLOCKS:
            props = block.get("props") or {}
            broker = props.get("brokerId") or props.get("broker_id")
            topics = [props.get("topic")] + list(props.get("topics") or [])
            for t in topics:
                if isinstance(t, dict):  # a chart's series: {"topic": ..., ...}
                    t = t.get("topic")
                if isinstance(broker, str) and broker and isinstance(t, str) and t:
                    found.add(pair(broker, t))
        found |= tree_pairs(block.get("children") or [])
    return found


def subscribable(topic: str) -> bool:
    """Whether a topic may be subscribed to as it is. A block's topic is free
    text: a wildcard (`#`, `+`) would subscribe to many topics, so the narrowing
    would be lost for every reader. /ws/mqtt reads exact topics only, so a
    wildcard topic never showed values anyway. Topics that start with `$` are the
    broker's own figures (`$SYS/...`), which `#` never included either."""
    if not isinstance(topic, str) or not topic:
        return False
    if topic.startswith("$") or "#" in topic or "+" in topic or "\x00" in topic:
        return False
    return len(topic.encode("utf-8")) <= MAX_TOPIC_BYTES
