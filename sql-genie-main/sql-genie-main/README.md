# SQL Genie — Hallucination-Resistant Text-to-SQL

A natural-language-to-SQL system that fixes the #1 problem with LLM-generated
SQL: **schema hallucination** (the LLM inventing tables/columns that don't
exist). It does this with three layers of defense:

1. **RAG schema retrieval** — only the relevant tables (via vector search) are
   shown to the LLM, so it can't guess about tables it never saw.
2. **Pre-execution validation** — every generated query is checked against the
   REAL database schema using `sqlglot` before it's ever run.
3. **Self-correction loop** — if validation or execution fails, the error is
   fed back to the LLM for one corrected attempt.

## Project structure

```
sql-genie/
├── init_db.py          # creates sample SQLite DB with fake data
├── schema_indexer.py    # builds the schema vector index (RAG)
├── llm_layer.py          # calls the LLM, returns SQL as JSON
├── validator.py          # checks SQL against real schema (anti-hallucination)
├── executor.py           # runs SQL on a read-only connection
├── pipeline.py           # orchestrates the whole flow + retries
├── main.py               # FastAPI app
├── eval.py               # test set + accuracy/hallucination metrics
├── static/index.html     # simple browser UI
├── requirements.txt
├── Dockerfile
└── .env.example
```

## Day 1 — Get it running locally

**1. Setup (15 min)**
```bash
cd sql-genie
python -m venv venv
source venv/bin/activate      # venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env
```
Open `.env` and paste your OpenAI API key (get one at platform.openai.com → API Keys).

**2. Create the sample database (2 min)**
```bash
python init_db.py
```
This creates `company.db` with `customers`, `products`, `orders` tables and fake data.

**3. Build the schema index (2 min)**
```bash
python schema_indexer.py
```
This reads your DB schema and stores it in a local vector index (`chroma_store/`) so
the LLM only ever sees the tables relevant to each question.

**4. Test each piece individually**
```bash
python llm_layer.py     # confirms the LLM returns clean JSON SQL
python validator.py     # confirms hallucination detection works
python executor.py      # confirms DB read works
python pipeline.py      # confirms the full pipeline works end-to-end
```

**5. Run the API + UI**
```bash
uvicorn main:app --reload
```
Open **http://localhost:8000** in your browser. Type a question, hit Ask.

**6. Run the evaluation (proves your fix works — use this in your report)**
```bash
python eval.py
```
This runs 8 test questions and prints execution success rate and how often
self-correction kicked in. Take a screenshot of this output for your project
report/demo — it's your evidence.

## Day 2 — Polish + deploy

**Swap in your own database (optional but recommended)**
- Replace `company.db` with your real dataset, or point `DB_PATH` in `.env`
  at a different SQLite file.
- If you want Postgres/MySQL instead of SQLite: change the `sqlite3` calls in
  `executor.py` and `schema_indexer.py` to use `psycopg2`/`mysql-connector`
  — the RAG/validation/pipeline logic doesn't need to change.
- Re-run `python schema_indexer.py` any time the schema changes.

**Deploy with Docker**
```bash
docker build -t sql-genie .
docker run -p 8000:8000 --env-file .env sql-genie
```

**Deploy to a free host (Render, Railway, or Fly.io)**
1. Push this folder to a GitHub repo.
2. On Render/Railway: "New Web Service" → connect the repo → it auto-detects
   the Dockerfile → set the `OPENAI_API_KEY` environment variable in their
   dashboard → deploy.
3. You'll get a public URL you can share/demo.

**For your project writeup, cover:**
- The hallucination problem and why it happens (schema not grounded, large
  schemas exceeding context, ambiguous NL).
- Your 3-layer fix: RAG retrieval → pre-execution validation → self-correction.
- Your `eval.py` results as evidence (execution success rate, retry rate).
- Architecture diagram (question → retrieval → generation → validation →
  execution → result).

## Troubleshooting
- **"Collection not found" error**: run `python schema_indexer.py` before
  starting the API.
- **OpenAI auth error**: double check `.env` has `OPENAI_API_KEY=sk-...` with
  no quotes, and that you've got billing set up on your OpenAI account.
- **chromadb install issues**: make sure you're on Python 3.10+; on some
  systems you may need `pip install --upgrade pip` first.
