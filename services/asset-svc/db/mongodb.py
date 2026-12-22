"""This service's MongoDB connection, from the shared package (ADR-0028)."""

from config import settings
from techlearn_common.mongo import MongoConnection

mongo = MongoConnection(settings.mongo_uri, settings.mongo_db_name)
connect = mongo.connect
disconnect = mongo.disconnect
get_db = mongo.get_db
ping = mongo.ping
