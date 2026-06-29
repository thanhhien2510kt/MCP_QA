import os
import pymssql

class MSSQLService:
    def __init__(self):
        self.server = os.getenv("MSSQL_SERVER")
        self.database = os.getenv("MSSQL_DATABASE")
        self.user = os.getenv("MSSQL_USER")
        self.password = os.getenv("MSSQL_PASSWORD")
        self.conn = None

    def connect(self):
        if not self.conn and self.server and self.database and self.user and self.password:
            try:
                self.conn = pymssql.connect(
                    server=self.server,
                    user=self.user,
                    password=self.password,
                    database=self.database
                )
            except Exception as e:
                raise Exception(f"Could not connect to MSSQL: {e}")

    def execute_query(self, query: str) -> list[dict]:
        self.connect()
        if not self.conn:
            raise Exception("No active MSSQL connection. Please check your credentials in .env.")
        
        try:
            cursor = self.conn.cursor(as_dict=True)
            cursor.execute(query)
            if cursor.description:
                return cursor.fetchall()
            else:
                self.conn.commit()
                return [{"status": "Query executed successfully. No rows returned."}]
        except Exception as e:
            raise Exception(f"Query execution failed: {e}")
        finally:
            cursor.close()

    def get_tables(self) -> list[str]:
        query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'"
        results = self.execute_query(query)
        return [row['TABLE_NAME'] for row in results]
