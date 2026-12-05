"""
Creates a sample SQLite database (company.db) with 3 related tables
and some fake data, so you have something to query end-to-end.

Run once:
    python init_db.py
"""
import sqlite3
import os

DB_PATH = os.getenv("DB_PATH", "company.db")


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE customers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        country TEXT NOT NULL,
        signup_date TEXT NOT NULL
    );

    CREATE TABLE products (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        price REAL NOT NULL
    );

    CREATE TABLE orders (
        id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    """)

    customers = [
        (1, "Alice Müller", "Germany", "2024-01-15"),
        (2, "Bob Smith", "USA", "2024-02-20"),
        (3, "Chloe Dubois", "France", "2024-03-05"),
        (4, "David Kim", "South Korea", "2024-04-10"),
        (5, "Eva Rossi", "Italy", "2024-05-01"),
        (6, "Frank Weber", "Germany", "2024-05-18"),
    ]
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)

    products = [
        (1, "Wireless Mouse", "Electronics", 25.99),
        (2, "Mechanical Keyboard", "Electronics", 89.99),
        (3, "Office Chair", "Furniture", 149.50),
        (4, "Standing Desk", "Furniture", 299.00),
        (5, "Notebook Set", "Stationery", 12.75),
    ]
    cur.executemany("INSERT INTO products VALUES (?,?,?,?)", products)

    orders = [
        (1, 1, 2, 1, "2024-06-01"),
        (2, 1, 1, 2, "2024-06-03"),
        (3, 2, 3, 1, "2024-06-05"),
        (4, 3, 5, 3, "2024-06-10"),
        (5, 6, 2, 1, "2024-06-12"),
        (6, 4, 4, 1, "2024-06-15"),
        (7, 6, 1, 1, "2024-06-18"),
        (8, 5, 5, 2, "2024-06-20"),
    ]
    cur.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", orders)

    conn.commit()
    conn.close()
    print(f"Created {DB_PATH} with customers, products, orders tables + sample data.")


if __name__ == "__main__":
    main()
