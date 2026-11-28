import sqlite3


def get_db():
    db = sqlite3.connect("database.db")
    db.row_factory = sqlite3.Row
    return db


def create_tables():
    db = get_db()

    db.execute("""CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        description TEXT,
        image TEXT,
        stock INTEGER DEFAULT 0
    )""")

    db.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        address TEXT,
        total REAL,
        status TEXT DEFAULT 'Pending'
    )""")

    db.execute("""CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        name TEXT,
        price REAL,
        qty INTEGER
    )""")

    # Pehli baar sample products daal do
    if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        db.execute("INSERT INTO products (name, price, description, stock) VALUES ('Wireless Earbuds', 3500, 'Clear sound and long battery.', 25)")
        db.execute("INSERT INTO products (name, price, description, stock) VALUES ('Smart Watch', 7800, 'Track steps, calls and notifications.', 15)")
        db.execute("INSERT INTO products (name, price, description, stock) VALUES ('Power Bank 10000mAh', 2900, 'Fast charging and compact.', 40)")

    db.commit()
    db.close()
