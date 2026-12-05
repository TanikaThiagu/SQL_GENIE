"""
Executes an already-validated SQL query against the database using a
READ-ONLY connection (SQLite URI mode=ro), so even if something slipped
through validation, the DB engine itself refuses any write.
"""
import sqlite3
import os

DB_PATH = os.getenv("DB_PATH", "company.db")


def run_query(sql: str, db_path: str = DB_PATH) -> dict:
    """
    Returns: {"success": bool, "columns": [...], "rows": [...], "error": str|None}
    """
    uri = f"file:{os.path.abspath(db_path)}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        cur = conn.cursor()
        cur.execute(sql)
        columns = [desc[0] for desc in cur.description] if cur.description else []
        rows = cur.fetchall()
        conn.close()
        return {"success": True, "columns": columns, "rows": rows, "error": None}
    except Exception as e:
        return {"success": False, "columns": [], "rows": [], "error": str(e)}


if __name__ == "__main__":
    print(run_query("SELECT name, country FROM customers LIMIT 3"))
