import os
import time
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, session
from werkzeug.utils import secure_filename
from database import get_db, create_tables, CATEGORIES

app = Flask(__name__, static_folder="static", static_url_path="")
app.secret_key = os.environ.get("SECRET_KEY", "local-secret")


PRODUCT_IMG_DIR = os.path.join(app.root_path, "static", "images", "products")
os.makedirs(PRODUCT_IMG_DIR, exist_ok=True)

create_tables()

@app.errorhandler(500)
def show_error(e):
    if os.environ.get("SHOW_ERRORS") == "1":
        import traceback, html
        err = getattr(e, "original_exception", None) or e
        text = "".join(traceback.format_exception(type(err), err, err.__traceback__))
        return "<h2>Error details</h2><pre>" + html.escape(text) + "</pre>", 500
    return "<h2>Something went wrong. Please try again later.</h2>", 500


ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "admin123")
STATUSES = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]
CAT_NAMES = dict(CATEGORIES)


@app.context_processor
def inject_globals():
    cart = session.get("cart", {})
    return {"categories": CATEGORIES, "cat_names": CAT_NAMES, "cart_count": sum(cart.values())}


def get_rows(sql, args=()):
    db = get_db()
    rows = db.execute(sql, args).fetchall()
    db.close()
    return rows


def run(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    last_id = cur.lastrowid
    db.close()
    return last_id


def get_cart():
    items = []
    total = 0
    for pid, qty in session.get("cart", {}).items():
        rows = get_rows("SELECT * FROM products WHERE id=?", (pid,))
        if rows:
            p = rows[0]
            sub = p["price"] * qty
            total += sub
            items.append({"id": p["id"], "name": p["name"], "price": p["price"], "qty": qty, "sub": sub})
    return items, total

@app.route("/")
def index():
    featured = get_rows("SELECT * FROM products WHERE stock > 0 ORDER BY id LIMIT 8")
    counts = {r["category"]: r["c"] for r in get_rows("SELECT category, COUNT(*) AS c FROM products GROUP BY category")}
    return render_template("index.html", featured=featured, counts=counts)


@app.route("/products")
def products():
    cat = request.args.get("cat", "all")
    items = get_rows("SELECT * FROM products ORDER BY category, price")
    return render_template("products.html", products=items, active=cat if cat in CAT_NAMES else "all")


@app.route("/product/<int:pid>")
def product(pid):
    rows = get_rows("SELECT * FROM products WHERE id=?", (pid,))
    if not rows:
        return redirect("/")
    related = get_rows("SELECT * FROM products WHERE category=? AND id!=? LIMIT 4", (rows[0]["category"], pid))
    return render_template("product.html", p=rows[0], related=related)


@app.route("/cart")
def cart():
    items, total = get_cart()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<int:pid>", methods=["POST"])
def add_to_cart(pid):
    cart = session.get("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + max(1, int(request.form.get("qty", 1)))
    session["cart"] = cart
    return redirect("/cart")


@app.route("/cart/update/<int:pid>", methods=["POST"])
def update_cart(pid):
    cart = session.get("cart", {})
    cart[str(pid)] = max(1, int(request.form.get("qty", 1)))
    session["cart"] = cart
    return redirect("/cart")


@app.route("/cart/remove/<int:pid>")
def remove_from_cart(pid):
    cart = session.get("cart", {})
    cart.pop(str(pid), None)
    session["cart"] = cart
    return redirect("/cart")


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total = get_cart()
    if not items:
        return redirect("/cart")
    if request.method == "POST":
        phone = request.form["phone"]
        oid = run("INSERT INTO orders (name, phone, address, total, created_at) VALUES (?,?,?,?,?)",
                  (request.form["name"], phone, request.form["address"], total,
                   datetime.now().isoformat(timespec="seconds")))
        for i in items:
            run("INSERT INTO order_items (order_id, name, price, qty) VALUES (?,?,?,?)",
                (oid, i["name"], i["price"], i["qty"]))
            run("UPDATE products SET stock = stock - ? WHERE id=?", (i["qty"], i["id"]))
        session["cart"] = {}
        return redirect("/track?id=" + str(oid) + "&phone=" + phone)
    return render_template("checkout.html", items=items, total=total)


@app.route("/track")
def track_order():
    oid = request.args.get("id", "")
    phone = request.args.get("phone", "")
    order = None
    items = []
    if oid and phone:
        rows = get_rows("SELECT * FROM orders WHERE id=? AND phone=?", (oid, phone))
        if rows:
            order = rows[0]
            items = get_rows("SELECT * FROM order_items WHERE order_id=?", (oid,))
    return render_template("track_order.html", order=order, items=items,
                           oid=oid, phone=phone, searched=bool(oid and phone))

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    error = ""
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASS:
            session["admin"] = True
            return redirect("/admin/dashboard")
        error = "Wrong username or password."
    return render_template("admin/login.html", error=error)


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/")

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin")
    one = lambda sql: get_rows(sql)[0]["c"]
    today = datetime.now().date()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    daily = {r["d"]: r for r in get_rows(
        "SELECT substr(created_at,1,10) AS d, SUM(total) AS rev, COUNT(*) AS n FROM orders "
        "WHERE status != 'Cancelled' GROUP BY d")}
    chart = [{"label": d.strftime("%d %b"), "revenue": int(daily[d.isoformat()]["rev"]) if d.isoformat() in daily else 0,
              "orders": daily[d.isoformat()]["n"] if d.isoformat() in daily else 0} for d in days]
    status = {r["status"]: r["c"] for r in get_rows("SELECT status, COUNT(*) AS c FROM orders GROUP BY status")}
    by_cat = [{"label": CAT_NAMES.get(r["category"], "Other"), "value": int(r["v"])} for r in get_rows(
        "SELECT p.category AS category, SUM(oi.price*oi.qty) AS v FROM order_items oi "
        "JOIN orders o ON o.id=oi.order_id JOIN products p ON p.name=oi.name "
        "WHERE o.status != 'Cancelled' GROUP BY p.category ORDER BY v DESC")]
    top = get_rows("SELECT oi.name AS name, SUM(oi.qty) AS q, SUM(oi.price*oi.qty) AS v FROM order_items oi "
                   "JOIN orders o ON o.id=oi.order_id WHERE o.status != 'Cancelled' GROUP BY oi.name ORDER BY v DESC LIMIT 5")
    revenue = one("SELECT COALESCE(SUM(total),0) AS c FROM orders WHERE status != 'Cancelled'")
    n_orders = one("SELECT COUNT(*) AS c FROM orders")
    return render_template(
        "admin/dashboard.html", active="dashboard",
        n_products=one("SELECT COUNT(*) AS c FROM products"), n_orders=n_orders,
        n_pending=one("SELECT COUNT(*) AS c FROM orders WHERE status='Pending'"),
        low_stock=one("SELECT COUNT(*) AS c FROM products WHERE stock <= 5"),
        revenue=revenue, avg_order=int(revenue / n_orders) if n_orders else 0,
        chart=chart, status=status, by_cat=by_cat, top=top,
        recent=get_rows("SELECT * FROM orders ORDER BY id DESC LIMIT 5"))


@app.route("/admin/products")
def admin_products():
    if not session.get("admin"):
        return redirect("/admin")
    return render_template("admin/products.html", active="products", products=get_rows("SELECT * FROM products ORDER BY id DESC"))


@app.route("/admin/products/add", methods=["GET", "POST"])
def add_product():
    if not session.get("admin"):
        return redirect("/admin")
    if request.method == "POST":
        filename = ""
        image = request.files.get("image")
        if image and image.filename:
            filename = str(int(time.time())) + "_" + secure_filename(image.filename)
            os.makedirs(PRODUCT_IMG_DIR, exist_ok=True)
            image.save(os.path.join(PRODUCT_IMG_DIR, filename))
        cat = request.form.get("category", "household")
        run("INSERT INTO products (name, price, description, image, stock, category) VALUES (?,?,?,?,?,?)",
            (request.form["name"], request.form["price"], request.form["description"],
             filename, request.form["stock"], cat if cat in CAT_NAMES else "household"))
        return redirect("/admin/products")
    return render_template("admin/add_product.html", active="add")


@app.route("/admin/products/delete/<int:pid>")
def delete_product(pid):
    if not session.get("admin"):
        return redirect("/admin")
    run("DELETE FROM products WHERE id=?", (pid,))
    return redirect("/admin/products")


@app.route("/admin/orders")
def admin_orders():
    if not session.get("admin"):
        return redirect("/admin")
    return render_template("admin/orders.html", active="orders", statuses=STATUSES, orders=get_rows("SELECT * FROM orders ORDER BY id DESC"))


@app.route("/admin/orders/<int:oid>", methods=["GET", "POST"])
def order_detail(oid):
    if not session.get("admin"):
        return redirect("/admin")
    if request.method == "POST":
        run("UPDATE orders SET status=? WHERE id=?", (request.form["status"], oid))
    order = get_rows("SELECT * FROM orders WHERE id=?", (oid,))[0]
    items = get_rows("SELECT * FROM order_items WHERE order_id=?", (oid,))
    return render_template("admin/order_detail.html", active="orders", o=order, items=items, statuses=STATUSES)


if __name__ == "__main__":
    create_tables()
    app.run(debug=True)