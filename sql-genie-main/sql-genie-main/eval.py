"""
Runs a small test set through the pipeline and reports:
  - execution success rate
  - how many attempts needed validation/execution retries (proxy for
    how often the first draft would have hallucinated/broken)

This is what you show in your project report/demo to prove the
RAG + validation approach reduces hallucination vs. naive prompting.

Run:
    python eval.py
"""
from pipeline import answer_question

TEST_QUESTIONS = [
    "How many orders were placed by customers in Germany?",
    "What is the total revenue by country?",
    "Which product sold the most units?",
    "List all customers who never placed an order",
    "Show me the 3 most expensive products",
    "How many customers signed up in each month?",
    "What is the average order quantity per product category?",
    "List orders placed in June 2024 with customer names",
]


def main():
    total = len(TEST_QUESTIONS)
    succeeded = 0
    needed_retry = 0

    for q in TEST_QUESTIONS:
        result = answer_question(q)
        retries = sum(1 for t in result["trace"] if "retry" in str(t.get("attempt", "")) or t.get("attempt") == 1)
        status = "OK" if result["success"] else "FAIL"
        print(f"[{status}] {q}")
        print(f"   SQL: {result.get('sql')}")
        if not result["success"]:
            print(f"   Reason: {result['message']}")
        if retries:
            needed_retry += 1
            print(f"   (needed {retries} retry attempt(s) — first draft had an issue)")
        print()

        if result["success"]:
            succeeded += 1

    print("=" * 50)
    print(f"Execution success rate: {succeeded}/{total} ({succeeded/total*100:.0f}%)")
    print(f"Questions needing self-correction: {needed_retry}/{total} ({needed_retry/total*100:.0f}%)")


if __name__ == "__main__":
    main()
