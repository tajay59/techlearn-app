"""This service's MongoDB connection, from the shared package (ADR-0028)."""
from techlearn_common.mongo import MongoConnection

from config import settings

mongo = MongoConnection(settings.mongo_uri, settings.mongo_db_name)
connect = mongo.connect
disconnect = mongo.disconnect
get_db = mongo.get_db
ping = mongo.ping
