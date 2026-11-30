import os
import time
from flask import Flask, render_template, request, redirect, session
from werkzeug.utils import secure_filename
from database import get_db, create_tables

# static_url_path="" ka matlab: ./css/style.css aur ./images/logo.png seedhe chalte hain
app = Flask(__name__, static_folder="static", static_url_path="")
app.secret_key = os.environ.get("SECRET_KEY", "local-secret")

# Product pictures folder (full path). Git does not upload empty folders,
# so we create it ourselves if it is missing on Render.
PRODUCT_IMG_DIR = os.path.join(app.root_path, "static", "images", "products")
os.makedirs(PRODUCT_IMG_DIR, exist_ok=True)

# Make the database tables when the app starts (also on Render).
# Without this, tables are only made when you run "python app.py".
create_tables()

# Debug helper: on Render add the environment variable SHOW_ERRORS = 1
# and the real error will be shown on the page. Remove it when the site works.
@app.errorhandler(500)
def show_error(e):
    if os.environ.get("SHOW_ERRORS") == "1":
        import traceback, html
        err = getattr(e, "original_exception", None) or e
        text = "".join(traceback.format_exception(type(err), err, err.__traceback__))
        return "<h2>Error details</h2><pre>" + html.escape(text) + "</pre>", 500
    return "<h2>Something went wrong. Please try again later.</h2>", 500


ADMIN_USER = "admin"
ADMIN_PASS = "admin123"
STATUSES = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]


# ---------- chhote helpers ----------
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


# ---------- customer pages ----------
@app.route("/")
def index():
    products = get_rows("SELECT * FROM products ORDER BY id DESC")
    return render_template("index.html", products=products)


@app.route("/product/<int:pid>")
def product(pid):
    rows = get_rows("SELECT * FROM products WHERE id=?", (pid,))
    if not rows:
        return redirect("/")
    return render_template("product.html", p=rows[0])


@app.route("/cart")
def cart():
    items, total = get_cart()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<int:pid>", methods=["POST"])
def add_to_cart(pid):
    cart = session.get("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + int(request.form["qty"])
    session["cart"] = cart
    return redirect("/cart")


@app.route("/cart/update/<int:pid>", methods=["POST"])
def update_cart(pid):
    cart = session.get("cart", {})
    cart[str(pid)] = int(request.form["qty"])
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
        oid = run("INSERT INTO orders (name, phone, address, total) VALUES (?,?,?,?)",
                  (request.form["name"], phone, request.form["address"], total))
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


# ---------- admin pages ----------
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
    return render_template(
        "admin/dashboard.html",
        n_products=get_rows("SELECT COUNT(*) AS c FROM products")[0]["c"],
        n_orders=get_rows("SELECT COUNT(*) AS c FROM orders")[0]["c"],
        n_pending=get_rows("SELECT COUNT(*) AS c FROM orders WHERE status='Pending'")[0]["c"],
        revenue=get_rows("SELECT COALESCE(SUM(total),0) AS c FROM orders WHERE status != 'Cancelled'")[0]["c"])


@app.route("/admin/products")
def admin_products():
    if not session.get("admin"):
        return redirect("/admin")
    return render_template("admin/products.html", products=get_rows("SELECT * FROM products ORDER BY id DESC"))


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
        run("INSERT INTO products (name, price, description, image, stock) VALUES (?,?,?,?,?)",
            (request.form["name"], request.form["price"], request.form["description"],
             filename, request.form["stock"]))
        return redirect("/admin/products")
    return render_template("admin/add_product.html")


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
    return render_template("admin/orders.html", orders=get_rows("SELECT * FROM orders ORDER BY id DESC"))


@app.route("/admin/orders/<int:oid>", methods=["GET", "POST"])
def order_detail(oid):
    if not session.get("admin"):
        return redirect("/admin")
    if request.method == "POST":
        run("UPDATE orders SET status=? WHERE id=?", (request.form["status"], oid))
    order = get_rows("SELECT * FROM orders WHERE id=?", (oid,))[0]
    items = get_rows("SELECT * FROM order_items WHERE order_id=?", (oid,))
    return render_template("admin/order_detail.html", o=order, items=items, statuses=STATUSES)


if __name__ == "__main__":
    create_tables()
    app.run(debug=True)