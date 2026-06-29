import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

class MongoDBService:
    def __init__(self):
        self.uri = os.getenv("MONGODB_URI")
        self.client = None

    def connect(self):
        if not self.client and self.uri:
            try:
                self.client = MongoClient(self.uri)
                # Check connection
                self.client.admin.command('ping')
            except ConnectionFailure as e:
                raise Exception(f"Could not connect to MongoDB: {e}")
            except Exception as e:
                raise Exception(f"MongoDB connection error: {e}")

    def list_databases(self) -> list[str]:
        self.connect()
        if self.client:
            return self.client.list_database_names()
        return []

    def list_collections(self, db_name: str) -> list[str]:
        self.connect()
        if self.client:
            db = self.client[db_name]
            return db.list_collection_names()
        return []
