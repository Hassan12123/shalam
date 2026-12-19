Shalam Digital Platform

Your Shopping, Our Responsibility

A simple online shopping website built with Flask (Python) and SQLite. Customers can browse products, add them to a cart, place orders (cash on delivery) and track their order. The shop owner manages everything from an admin panel.

Live demo: https://shalam.onrender.com

The demo runs on a free hosting plan. It goes to sleep after 15 minutes without visitors, so the first load can take about a minute.

Features

Customer side

Glass-style home page with a time-saving calculator and category tiles
Separate Shop page with category filters (Jewellery, Electronics, Household, Goggles, Nazar ki Ainak)
Product detail pages
Phone layout with a bottom tab bar
Shopping cart (add, change quantity, remove)
Checkout with name, phone and address
Order tracking with order number and phone number
Works on phones (menu changes at 768px)

Admin side (/admin)

Login
Dashboard: revenue graph, orders by status, sales by category, top products, recent orders
Add and delete products (with image upload)
View orders and change order status (Pending, Processing, Shipped, Delivered, Cancelled)
Built with
Python and Flask
SQLite database
HTML, CSS and a little JavaScript (no frameworks)
Gunicorn (for hosting)
Project structure
shalam/
├── app.py              # all routes and logic
├── database.py         # database and table creation
├── requirements.txt    # packages to install
├── static/
│   ├── css/style.css   # one stylesheet for the whole site
│   ├── js/script.js    # mobile menu and scroll effect
│   └── images/         # logo, banners, product photos
└── templates/          # HTML pages
    └── admin/          # admin pages


Demo data

Render can wipe the database on every deploy, so the products (and one demo order from Ahmad) are defined in database.py and added again on start-up. Admin login can be changed with the ADMIN_USER and ADMIN_PASS environment variables.
