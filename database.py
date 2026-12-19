import os
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.environ.get("DATABASE_PATH", "database.db")

CATEGORIES = [
    ("jewellery", "Jewellery"),
    ("electronics", "Electronics"),
    ("household", "Household"),
    ("goggles", "Goggles"),
    ("frames", "Nazar ki Ainak"),
]

# Render can wipe the database on every deploy, so every product lives here in code.
# They are re-added on start-up whenever they are missing.
SEED_PRODUCTS = [
    # name, category, price, stock, image, description
    ("Gold Solitaire Ring", "jewellery", 250, 40, "ring-gold-solitaire.jpg",
     "Classic round solitaire on a slim gold-tone band. Light enough for every day."),
    ("Silver Flower Ring", "jewellery", 250, 35, "ring-silver-flower.jpg",
     "Open-band ring with a sparkling flower and a marquise leaf. Adjustable fit."),
    ("Gold Aviator Frame", "frames", 1500, 20, "frame-gold-aviator.svg",
     "Thin gold-tone metal frame with a light teardrop shape. Fits prescription lenses."),
    ("Tortoise Round Frame", "frames", 1200, 25, "frame-tortoise-round.svg",
     "Round tortoiseshell acetate frame. Comfortable for long screen days."),
    ("Black Rectangle Frame", "frames", 950, 30, "frame-black-rect.svg",
     "Bold black rectangular frame that suits office and study wear."),
    ("Rose Cat-Eye Frame", "frames", 1100, 18, "frame-rose-cateye.svg",
     "Lightweight rose cat-eye frame with a soft upswept shape."),
    ("Aviator Sunglasses", "goggles", 800, 30, "goggles-aviator.svg",
     "Gold-rim aviators with dark gradient lenses for bright Lahore afternoons."),
    ("Wayfarer Goggles", "goggles", 700, 35, "goggles-wayfarer.svg",
     "Thick black wayfarers with UV-tinted lenses."),
    ("Sport Mirror Goggles", "goggles", 1300, 15, "goggles-sport-mirror.svg",
     "Wrap-around mirror lens for bike rides and long drives."),
    ("Wireless Earbuds", "electronics", 1400, 25, "earbuds-wireless.svg",
     "Bluetooth earbuds with a pocket charging case."),
    ("Smart Fit Band", "electronics", 1499, 15, "smart-band-fit.svg",
     "Tracks steps, sleep and heart rate, and shows call alerts."),
    ("Power Bank 10000mAh", "electronics", 1350, 40, "power-bank-10k.svg",
     "Compact fast-charging power bank for load-shedding days."),
    ("Ceramic Coffee Mug", "household", 450, 50, "mug-ceramic.svg",
     "Glazed 350 ml mug with an amber stripe."),
    ("Steel Water Bottle 750ml", "household", 900, 40, "bottle-steel.svg",
     "Double-wall steel bottle that keeps drinks cold or hot for hours."),
    ("LED Desk Lamp", "household", 1250, 20, "lamp-led-desk.svg",
     "Foldable LED lamp with a warm light for desks and bedside tables."),
]

LEGACY_NAMES = ("Wireless Earbuds", "Smart Watch", "Power Bank 10000mAh")


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def _has_column(db, table, column):
    return any(r["name"] == column for r in db.execute("PRAGMA table_info(%s)" % table))


def create_tables():
    db = get_db()
    db.execute("""CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL,
        description TEXT,
        image TEXT,
        stock INTEGER DEFAULT 0,
        category TEXT DEFAULT 'household'
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        address TEXT,
        total REAL,
        status TEXT DEFAULT 'Pending',
        created_at TEXT
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        name TEXT,
        price REAL,
        qty INTEGER
    )""")
    db.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")

    # Upgrade databases made by the older version of the site
    if not _has_column(db, "products", "category"):
        db.execute("ALTER TABLE products ADD COLUMN category TEXT DEFAULT 'household'")
    if not _has_column(db, "orders", "created_at"):
        db.execute("ALTER TABLE orders ADD COLUMN created_at TEXT")
        db.execute("UPDATE orders SET created_at=? WHERE created_at IS NULL", (datetime.now().isoformat(timespec="seconds"),))

    # Remove the old demo items (they cost more than Rs. 1500)
    for n in LEGACY_NAMES:
        db.execute("DELETE FROM products WHERE name=? AND price>1500 AND image IS NULL", (n,))
        db.execute("DELETE FROM products WHERE name=? AND price>1500 AND image=''", (n,))

    for name, cat, price, stock, image, desc in SEED_PRODUCTS:
        if not db.execute("SELECT 1 FROM products WHERE name=?", (name,)).fetchone():
            db.execute("INSERT INTO products (name, price, description, image, stock, category) VALUES (?,?,?,?,?,?)",
                       (name, price, desc, image, stock, cat))

    # One demo sale so the admin dashboard has something to show
    if not db.execute("SELECT value FROM meta WHERE key='demo_order'").fetchone():
        if db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
            when = (datetime.now() - timedelta(hours=3)).isoformat(timespec="seconds")
            cur = db.execute("INSERT INTO orders (name, phone, address, total, status, created_at) VALUES (?,?,?,?,?,?)",
                             ("Ahmad", "03214577076", "House 21, Street 5, Gulberg III, Lahore", 1500, "Processing", when))
            db.execute("INSERT INTO order_items (order_id, name, price, qty) VALUES (?,?,?,?)",
                       (cur.lastrowid, "Gold Aviator Frame", 1500, 1))
            db.execute("UPDATE products SET stock = stock - 1 WHERE name='Gold Aviator Frame'")
        db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('demo_order', '1')")

    db.commit()
    db.close()
