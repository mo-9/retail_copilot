import sqlite3
from typing import List, Dict, Union


class SQLiteTool:
    def __init__(self, db_path: str = "data/northwind.sqlite"):
        # المسار لقاعدة البيانات
        self.db_path = db_path

    def get_schema(self) -> str:
        """
        Returns the database schema formatted for the LLM.
        This helps the model understand table names and columns.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 1. Get all table names
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()

            schema_str = ""
            for table_name in tables:
                table = table_name[0]
                # Skip internal SQLite tables
                if table.startswith("sqlite_"):
                    continue

                schema_str += f"Table: {table}\nColumns: "

                # 2. Get columns for each table
                cursor.execute(f"PRAGMA table_info('{table}')")
                columns = cursor.fetchall()
                # col[1] is name, col[2] is type
                col_desc = [f"{col[1]} ({col[2]})" for col in columns]
                schema_str += ", ".join(col_desc) + "\n\n"

            conn.close()
            return schema_str
        except Exception as e:
            return f"Error getting schema: {str(e)}"

    def run_query(self, query: str) -> Union[List[Dict], str]:
        """
        Executes a SQL query and returns the results or an error message.
        """
        try:
            # Basic cleanup: Remove Markdown fences if the model adds them
            query = query.strip().strip('`').replace('sql\n', '')

            conn = sqlite3.connect(self.db_path)
            # Use Row factory to get dictionary-like results
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()

            # Convert to list of dicts
            result = [dict(row) for row in rows]

            # Safety: Limit large results to avoid context overflow
            if len(result) > 20:
                return result[:20] + [{"warning": "Result truncated to 20 rows."}]

            return result

        except Exception as e:
            # Return error as string so the Agent knows it failed
            return f"SQL Error: {str(e)}"


# --- (اختياري) كود للتجربة المباشرة ---
if __name__ == "__main__":
    tool = SQLiteTool()
    print("--- Schema Preview ---")
    print(tool.get_schema()[:200] + "...")