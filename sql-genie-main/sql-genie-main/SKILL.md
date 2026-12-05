---
name: sql-genie
description: Convert natural-language questions into safe SQL queries for a SQLite company database. Retrieve schema context, generate SQL with an LLM, validate queries, and execute read-only queries.
---

# SQL Genie

SQL Genie helps users ask questions about company data in natural language instead of writing SQL manually.

## Capabilities

- Understand natural-language questions about customers, products, and orders.
- Retrieve relevant database schema information.
- Generate SQL using a Groq-hosted language model.
- Validate generated SQL before execution.
- Execute read-only queries against the SQLite database.
- Return generated SQL and pipeline execution details.

## Safety

- Only SELECT queries should be generated and executed.
- Never execute INSERT, UPDATE, DELETE, DROP, ALTER, or other data-modifying statements.
- Use only tables and columns present in the retrieved schema.
- Limit query results to 100 rows unless explicitly configured otherwise.
- Never expose API keys, credentials, or private database information.

## Setup

1. Install the Python dependencies listed in `requirements.txt`.
2. Create a `.env` file in the project root.
3. Add your Groq API key:

   `GROQ_API_KEY=your_groq_api_key`

4. Initialize the sample database:

   `python init_db.py`

5. Build the schema index:

   `python schema_indexer.py`

6. Start the application:

   `uvicorn main:app --reload`

7. Open `http://127.0.0.1:8000` in a browser.

## Configuration

The application uses a Groq API key supplied through the `GROQ_API_KEY` environment variable. Keep this key private and do not include it in published files.

## Sample questions

- List all customers who never placed an order.
- Which product sold the most units?
- What is the total revenue by country?
