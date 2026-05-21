import os
from typing import Any

from pymongo import ASCENDING, MongoClient, ReturnDocument


_client: MongoClient | None = None


def get_mongo_uri() -> str:
    return os.getenv("MONGO_URI", "mongodb://localhost:27017")


def get_database_name() -> str:
    return os.getenv("MINI_SPLITWISE_DB_NAME", "mini_splitwise")


def connect(uri: str | None = None, database_name: str | None = None):
    client = _create_client(uri or get_mongo_uri())
    return client[database_name or get_database_name()]


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = _create_client(get_mongo_uri())
    return _client


def get_database():
    return get_client()[get_database_name()]


def close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None


def initialize_database(db, seed: bool = True) -> None:
    db.groups.create_index("name")
    db.expenses.create_index("group_id")

    if seed and db.groups.count_documents({}) == 0:
        db.groups.insert_one(
            {
                "_id": 1,
                "name": "Road Trip",
                "members": [
                    {"id": 1, "name": "Alice"},
                    {"id": 2, "name": "Bob"},
                    {"id": 3, "name": "Cara"},
                ],
            }
        )
        db.counters.update_one({"_id": "groups"}, {"$set": {"value": 1}}, upsert=True)
        db.counters.update_one({"_id": "members"}, {"$set": {"value": 3}}, upsert=True)
        db.counters.update_one({"_id": "expenses"}, {"$setOnInsert": {"value": 0}}, upsert=True)


def next_sequence(db, name: str) -> int:
    counter = db.counters.find_one_and_update(
        {"_id": name},
        {"$inc": {"value": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(counter["value"])


def _create_client(uri: str) -> Any:
    if uri == "mongomock://localhost":
        from mongomock import MongoClient as MockMongoClient

        return MockMongoClient()
    return MongoClient(uri, serverSelectionTimeoutMS=5000)
