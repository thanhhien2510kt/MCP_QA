from __future__ import annotations

from functools import lru_cache
from mcp.server.fastmcp import FastMCP

from services.mssql_service import MSSQLService

@lru_cache(maxsize=1)
def _mssql() -> MSSQLService:
    return MSSQLService()

def register_mssql_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def list_mssql_tables() -> str:
        """
        List all base tables in the connected MSSQL database.
        """
        try:
            tables = _mssql().get_tables()
            if not tables:
                return "No tables found or connection failed."
            return "Tables:\n" + "\n".join(f"- {table}" for table in tables)
        except Exception as exc:
            return f"Error connecting to MSSQL: {exc}"

    @mcp.tool()
    def execute_mssql_query(query: str) -> str:
        """
        Execute a raw SQL query on the MSSQL database.
        
        Args:
            query: The SQL query string to execute (e.g. SELECT TOP 10 * FROM Users)
        """
        try:
            results = _mssql().execute_query(query)
            if not results:
                return "No rows returned."
            
            # Format results as simple string for now, could be optimized for large sets
            formatted = []
            for row in results[:50]: # Limit to 50 rows for safety
                formatted.append(str(row))
            
            if len(results) > 50:
                formatted.append(f"... and {len(results) - 50} more rows.")
                
            return "\n".join(formatted)
        except Exception as exc:
            return f"Error executing query: {exc}"
