"""
Calls the LLM to translate a natural-language question into SQL,
grounded strictly on the schema context passed in. Always returns
structured JSON (never raw free text) so downstream code doesn't
have to regex a SQL string out of prose.
"""
import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# Using Groq's free API — it's OpenAI-SDK-compatible, so we only need to
# point the client at Groq's base_url and use a Groq API key instead of
# an OpenAI one. No other code below needs to change.
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

MODEL = "openai/gpt-oss-20b"


def generate_sql(question: str, schema_context: str, error_feedback: str | None = None) -> dict:
    """
    Returns: {"sql": "...", "tables_used": [...]}
    error_feedback: if set, tells the model what went wrong last time
    (invalid identifiers or a DB execution error) so it can self-correct.
    """
    system_prompt = f"""You are a careful SQL generator for a SQLite database.

STRICT RULES:
- Use ONLY the tables and columns listed below. Do not invent or assume any table or column that is not explicitly listed.
- Only generate SELECT queries. Never write INSERT, UPDATE, DELETE, DROP, ALTER, or any data-modifying statement.
- Always include a LIMIT clause (max 100) unless the user explicitly asks for all rows.
- If the question cannot be answered with the schema below, return {{"sql": "", "tables_used": [], "error": "explanation"}}.

SCHEMA (this is the ONLY ground truth — nothing else exists):
{schema_context}

Return ONLY a valid JSON object, nothing else, in this exact shape:
{{"sql": "<the SQL query>", "tables_used": ["table1", "table2"]}}
"""

    user_content = question
    if error_feedback:
        user_content += f"\n\nYour previous attempt failed with this issue: {error_feedback}\nPlease fix it and only use the schema provided above."

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return json.loads(response.choices[0].message.content)


if __name__ == "__main__":
    test_schema = """Table: customers
Columns:
  id INTEGER PRIMARY KEY
  name TEXT
  country TEXT
Sample rows:
(1, 'Alice Müller', 'Germany')

Table: orders
Columns:
  id INTEGER PRIMARY KEY
  customer_id INTEGER
  quantity INTEGER
Sample rows:
(1, 1, 2)
"""
    result = generate_sql("How many orders were placed by customers in Germany?", test_schema)
    print(json.dumps(result, indent=2))