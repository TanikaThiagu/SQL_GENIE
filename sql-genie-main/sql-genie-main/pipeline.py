"""
The main pipeline tying everything together:

  question -> retrieve relevant schema (RAG)
           -> generate SQL (LLM, grounded)
           -> validate against REAL schema (catches hallucination)
              -> if invalid: regenerate once with the error, re-validate
           -> execute on read-only DB
              -> if DB error: regenerate once with the error, re-execute
           -> return final result + a full trace of what happened

The trace is useful both for debugging and for your project's
evaluation/demo (you can show exactly where hallucination was caught).
"""
import os
from dotenv import load_dotenv

from schema_indexer import retrieve_relevant_schema, get_full_schema_metadata
from llm_layer import generate_sql
from validator import validate_sql
from executor import run_query

load_dotenv()
DB_PATH = os.getenv("DB_PATH", "company.db")
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_store")

MAX_VALIDATION_RETRIES = 1
MAX_EXECUTION_RETRIES = 1


def answer_question(question: str) -> dict:
    trace = []
    full_schema = get_full_schema_metadata(DB_PATH)
    schema_context = retrieve_relevant_schema(question, CHROMA_DIR, top_k=3)
    trace.append({"step": "schema_retrieval", "detail": "Retrieved top-3 relevant tables"})

    # --- Generation + validation loop ---
    error_feedback = None
    generated = None
    valid = False

    for attempt in range(MAX_VALIDATION_RETRIES + 1):
        generated = generate_sql(question, schema_context, error_feedback)
        sql = generated.get("sql", "")

        if not sql:
            trace.append({"step": "generation", "attempt": attempt, "result": "LLM declined", "detail": generated.get("error")})
            return {"success": False, "sql": None, "columns": [], "rows": [],
                    "message": generated.get("error", "Could not answer with available schema."), "trace": trace}

        valid, problems = validate_sql(sql, full_schema)
        trace.append({"step": "validation", "attempt": attempt, "sql": sql, "valid": valid, "problems": problems})

        if valid:
            break
        error_feedback = "; ".join(problems)

    if not valid:
        return {"success": False, "sql": generated.get("sql"), "columns": [], "rows": [],
                "message": "SQL failed schema validation after retry (likely hallucinated identifiers).",
                "trace": trace}

    # --- Execution + self-correction loop ---
    sql = generated["sql"]
    exec_result = run_query(sql, DB_PATH)
    trace.append({"step": "execution", "attempt": 0, "success": exec_result["success"], "error": exec_result["error"]})

    for attempt in range(1, MAX_EXECUTION_RETRIES + 1):
        if exec_result["success"]:
            break
        generated = generate_sql(question, schema_context, f"Database execution error: {exec_result['error']}")
        sql = generated.get("sql", "")
        if not sql:
            break
        valid, problems = validate_sql(sql, full_schema)
        trace.append({"step": "validation", "attempt": f"exec_retry_{attempt}", "sql": sql, "valid": valid, "problems": problems})
        if not valid:
            break
        exec_result = run_query(sql, DB_PATH)
        trace.append({"step": "execution", "attempt": attempt, "success": exec_result["success"], "error": exec_result["error"]})

    if not exec_result["success"]:
        return {"success": False, "sql": sql, "columns": [], "rows": [],
                "message": f"Execution failed: {exec_result['error']}", "trace": trace}

    return {
        "success": True,
        "sql": sql,
        "columns": exec_result["columns"],
        "rows": exec_result["rows"],
        "message": "OK",
        "trace": trace,
    }


if __name__ == "__main__":
    result = answer_question("How many orders were placed by customers in Germany?")
    import json
    print(json.dumps(result, indent=2, default=str))
