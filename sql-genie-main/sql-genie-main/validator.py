"""
Pre-execution validation. Two checks:

1. Safety check: only SELECT statements allowed, no stacked statements.
2. Schema check: every table and column the query references must
   exist in the REAL database schema (not just the retrieved subset —
   we check against ground truth so we catch retrieval misses too).

This is what stops a hallucinated table/column from ever reaching
your database.
"""
import sqlglot
from sqlglot import exp

BLOCKED_KEYWORDS = {"insert", "update", "delete", "drop", "alter", "create", "truncate", "attach", "pragma"}


def is_safe_select(sql: str) -> tuple[bool, str | None]:
    lowered = sql.strip().lower()
    if not lowered.startswith("select"):
        return False, "Only SELECT statements are allowed."
    if ";" in sql.strip().rstrip(";"):
        return False, "Stacked/multiple statements are not allowed."
    for kw in BLOCKED_KEYWORDS:
        if kw in lowered:
            return False, f"Disallowed keyword detected: {kw}"
    return True, None


def validate_sql(sql: str, full_schema: dict) -> tuple[bool, list[str]]:
    """
    full_schema: {table_name: {"columns": [col1, col2, ...]}}
    Returns (is_valid, list_of_problem_descriptions)
    """
    problems = []

    safe, reason = is_safe_select(sql)
    if not safe:
        return False, [reason]

    try:
        parsed = sqlglot.parse_one(sql, read="sqlite")
    except Exception as e:
        return False, [f"SQL failed to parse: {e}"]

    # 1. Check tables
    referenced_tables = {t.name.lower() for t in parsed.find_all(exp.Table)}
    known_tables = {t.lower() for t in full_schema.keys()}
    unknown_tables = referenced_tables - known_tables
    if unknown_tables:
        problems.append(f"Unknown table(s): {sorted(unknown_tables)}. Valid tables are: {sorted(known_tables)}")

    # 2. Check columns (loose check: column must exist in at least one referenced table)
    valid_tables_used = referenced_tables & known_tables
    all_valid_columns = set()
    for t in valid_tables_used:
        for real_t, meta in full_schema.items():
            if real_t.lower() == t:
                all_valid_columns.update(c.lower() for c in meta["columns"])

    # Query-local aliases (e.g. COUNT(o.id) AS num_orders) are NOT schema
    # columns and must not be flagged as hallucinated. They're valid names
    # the query itself defines, and can legitimately be referenced again
    # in ORDER BY / HAVING / GROUP BY.
    local_aliases = set()
    for alias_node in parsed.find_all(exp.Alias):
        alias_name = alias_node.alias_or_name
        if alias_name:
            local_aliases.add(alias_name.lower())

    referenced_columns = {c.name.lower() for c in parsed.find_all(exp.Column) if c.name != "*"}
    unknown_columns = referenced_columns - all_valid_columns - local_aliases
    # Only flag columns if we actually had valid tables to check against
    if valid_tables_used and unknown_columns:
        problems.append(f"Unknown column(s): {sorted(unknown_columns)}. Valid columns in used tables: {sorted(all_valid_columns)}")

    return (len(problems) == 0), problems


if __name__ == "__main__":
    schema = {
        "customers": {"columns": ["id", "name", "country"]},
        "orders": {"columns": ["id", "customer_id", "quantity"]},
    }
    good_sql = "SELECT c.name FROM customers c JOIN orders o ON c.id = o.customer_id LIMIT 10"
    bad_sql = "SELECT c.email FROM customers c LIMIT 10"  # 'email' doesn't exist

    print(validate_sql(good_sql, schema))
    print(validate_sql(bad_sql, schema))