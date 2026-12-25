"""Indexes of `mqtt_brokers`, which this service owns: the subscriber reads the
active ones."""

from pymongo import ASCENDING

from techlearn_common.indexes import Index

INDEXES: list[Index] = [("mqtt_brokers", [("active", ASCENDING)], {})]
