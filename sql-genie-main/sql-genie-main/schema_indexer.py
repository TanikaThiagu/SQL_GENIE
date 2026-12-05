"""
Introspects the SQLite database, builds one text "chunk" per table
(DDL-style column list + sample rows), and stores those chunks in a
persistent Chroma vector index so we can retrieve only the relevant
tables for a given question (this is the core anti-hallucination step).

Run once (and again any time your schema changes):
    python schema_indexer.py
"""
import os
import sqlite3
import chromadb
from dotenv import load_dotenv

load_dotenv()
DB_PATH = os.getenv("DB_PATH", "company.db")
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_store")


def get_tables(conn) -> list[str]:
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    return [row[0] for row in cur.fetchall()]


def get_columns(conn, table: str) -> list[tuple]:
    cur = conn.execute(f"PRAGMA table_info('{table}')")
    # returns (cid, name, type, notnull, dflt_value, pk)
    return [(row[1], row[2], bool(row[5])) for row in cur.fetchall()]


def get_sample_rows(conn, table: str, limit: int = 3) -> list[tuple]:
    cur = conn.execute(f"SELECT * FROM '{table}' LIMIT {limit}")
    return cur.fetchall()


def get_full_schema_metadata(db_path: str = DB_PATH) -> dict:
    """
    Ground-truth schema used later for VALIDATION (not just retrieval).
    Returns: {table_name: {"columns": [col1, col2, ...]}}
    """
    conn = sqlite3.connect(db_path)
    schema = {}
    for table in get_tables(conn):
        cols = get_columns(conn, table)
        schema[table] = {"columns": [c[0] for c in cols]}
    conn.close()
    return schema


def build_table_chunk(conn, table: str) -> str:
    cols = get_columns(conn, table)
    col_lines = []
    for name, dtype, is_pk in cols:
        pk_tag = " PRIMARY KEY" if is_pk else ""
        col_lines.append(f"  {name} {dtype}{pk_tag}")

    rows = get_sample_rows(conn, table)
    sample_lines = "\n".join(str(r) for r in rows) if rows else "(no rows)"

    chunk = f"""Table: {table}
Columns:
{chr(10).join(col_lines)}
Sample rows:
{sample_lines}"""
    return chunk


def build_index(db_path: str = DB_PATH, persist_dir: str = CHROMA_DIR):
    conn = sqlite3.connect(db_path)
    tables = get_tables(conn)

    client = chromadb.PersistentClient(path=persist_dir)
    # fresh collection each time we rebuild
    try:
        client.delete_collection("schema_chunks")
    except Exception:
        pass
    collection = client.create_collection("schema_chunks")

    documents, ids, metadatas = [], [], []
    for table in tables:
        chunk = build_table_chunk(conn, table)
        documents.append(chunk)
        ids.append(table)
        metadatas.append({"table_name": table})

    collection.add(documents=documents, ids=ids, metadatas=metadatas)
    conn.close()
    print(f"Indexed {len(tables)} tables into '{persist_dir}': {tables}")


def retrieve_relevant_schema(question: str, persist_dir: str = CHROMA_DIR, top_k: int = 3) -> str:
    """
    Given a user question, return the concatenated schema text for the
    most relevant tables. This is what gets passed to the LLM prompt.
    """
    client = chromadb.PersistentClient(path=persist_dir)
    collection = client.get_collection("schema_chunks")
    results = collection.query(query_texts=[question], n_results=top_k)
    chunks = results["documents"][0]
    return "\n\n".join(chunks)


if __name__ == "__main__":
    build_index()
