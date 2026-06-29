from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.mongodb_service import MongoDBService

@lru_cache(maxsize=1)
def _mongodb() -> MongoDBService:
    return MongoDBService()


def register_mongodb_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def list_mongodb_databases() -> str:
        """
        List all databases in the connected MongoDB instance.
        """
        try:
            dbs = _mongodb().list_databases()
            if not dbs:
                return "No databases found or connection failed."
            return "Databases:\n" + "\n".join(f"- {db}" for db in dbs)
        except Exception as exc:
            return f"Error connecting to MongoDB: {exc}"

    @mcp.tool()
    def list_mongodb_collections(db_name: str) -> str:
        """
        List all collections in a specific MongoDB database.
        
        Args:
            db_name: Name of the database to list collections from
        """
        try:
            collections = _mongodb().list_collections(db_name)
            if not collections:
                return f"No collections found in database '{db_name}'."
            return f"Collections in '{db_name}':\n" + "\n".join(f"- {col}" for col in collections)
        except Exception as exc:
            return f"Error fetching collections: {exc}"
