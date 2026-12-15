
from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import csv
import io
from models import db, Customer, Product, Order, OrderDetail

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///retail.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "retail-project-secret"

db.init_app(app)


@app.route("/")
def home():
    return redirect(url_for("products"))


# View all products
@app.route("/products")
def products():
    all_products = Product.query.all()
    return render_template("products.html", products=all_products)


# Add a new product
@app.route("/products/add", methods=["POST"])
def add_product():

    name = request.form["name"]
    category = request.form["category"]
    price = float(request.form["price"])
    stock = int(request.form["stock"])

    new_product = Product(
        name=name,
        category=category,
        price=price,
        stock=stock
    )

    db.session.add(new_product)
    db.session.commit()

    flash("Product added successfully!")

    return redirect(url_for("products"))


# Edit a product
@app.route("/products/edit/<int:id>", methods=["GET", "POST"])
def edit_product(id):

    product = db.session.get(Product, id)

    if product is None:
        return "Product not found", 404

    if request.method == "POST":

        product.name = request.form["name"]
        product.category = request.form["category"]
        product.price = float(request.form["price"])
        product.stock = int(request.form["stock"])

        db.session.commit()

        flash("Product updated successfully!")

        return redirect(url_for("products"))

    return render_template("edit_product.html", product=product)


# Delete a product
@app.route("/products/delete/<int:id>", methods=["POST"])
def delete_product(id):

    product = db.session.get(Product, id)

    if product is None:
        return "Product not found", 404

    db.session.delete(product)
    db.session.commit()

    flash("Product deleted successfully!")

    return redirect(url_for("products"))


# View and search customers
@app.route("/customers")
def customers():

    search = request.args.get("search", "")

    query = Customer.query

    if search:
        query = query.filter(
            db.or_(
                Customer.name.ilike(f"%{search}%"),
                Customer.city.ilike(f"%{search}%")
            )
        )

    all_customers = query.all()

    return render_template(
        "customers.html",
        customers=all_customers,
        search=search
    )


# Add customer
@app.route("/customers/add", methods=["POST"])
def add_customer():

    name = request.form["name"].strip()
    email = request.form["email"].strip()
    phone = request.form["phone"].strip()
    city = request.form["city"].strip()

    if Customer.query.filter_by(email=email).first():
        flash("A customer with this email already exists!")
        return redirect(url_for("customers"))

    new_customer = Customer(
        name=name,
        email=email,
        phone=phone,
        city=city
    )

    db.session.add(new_customer)
    db.session.commit()

    flash("Customer added successfully!")

    return redirect(url_for("customers"))


# Edit customer
@app.route("/customers/edit/<int:id>", methods=["GET", "POST"])
def edit_customer(id):

    customer = db.session.get(Customer, id)

    if customer is None:
        return "Customer not found", 404

    if request.method == "POST":

        email = request.form["email"].strip()

        existing = Customer.query.filter(
            Customer.email == email,
            Customer.customer_id != id
        ).first()

        if existing:
            flash("That email is already used by another customer.")
            return redirect(url_for("edit_customer", id=id))

        customer.name = request.form["name"].strip()
        customer.email = email
        customer.phone = request.form["phone"].strip()
        customer.city = request.form["city"].strip()

        db.session.commit()

        flash("Customer updated successfully!")

        return redirect(url_for("customers"))

    return render_template("edit_customer.html", customer=customer)


# Delete customer
@app.route("/customers/delete/<int:id>", methods=["POST"])
def delete_customer(id):

    customer = db.session.get(Customer, id)

    if customer is None:
        return "Customer not found", 404

    # Don't delete customers who have existing orders
    if customer.orders:
        flash("Cannot delete a customer who has existing orders.")
        return redirect(url_for("customers"))

    db.session.delete(customer)
    db.session.commit()

    flash("Customer deleted successfully!")

    return redirect(url_for("customers"))


# View orders and create new orders
@app.route("/orders", methods=["GET", "POST"])
def orders():

    if request.method == "POST":

        customer_id = request.form.get("customer_id")
        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")

        customer = db.session.get(Customer, int(customer_id)) if customer_id else None

        if customer is None:
            flash("Please select a valid customer.")
            return redirect(url_for("orders"))

        # Combine duplicate product selections
        requested_items = {}

        try:
            for product_id, quantity in zip(product_ids, quantities):

                if not product_id:
                    continue

                pid = int(product_id)
                qty = int(quantity)

                if qty <= 0:
                    raise ValueError("Quantity must be greater than zero.")

                requested_items[pid] = requested_items.get(pid, 0) + qty

        except ValueError:
            flash("Please enter valid product quantities.")
            return redirect(url_for("orders"))

        if not requested_items:
            flash("Please select at least one product.")
            return redirect(url_for("orders"))

        # Validate stock and calculate total before changing anything
        order_items = []
        total_amount = 0

        for pid, qty in requested_items.items():

            product = db.session.get(Product, pid)

            if product is None:
                flash("Invalid product selected.")
                return redirect(url_for("orders"))

            if product.stock < qty:
                flash(f"Insufficient stock for {product.name}. Available: {product.stock}")
                return redirect(url_for("orders"))

            total_amount += product.price * qty
            order_items.append((product, qty))

        try:
            new_order = Order(
                customer_id=customer.customer_id,
                total_amount=total_amount,
                status="Completed"
            )

            db.session.add(new_order)
            db.session.flush()

            for product, qty in order_items:

                detail = OrderDetail(
                    order_id=new_order.order_id,
                    product_id=product.product_id,
                    quantity=qty,
                    unit_price=product.price
                )

                db.session.add(detail)

                # Reduce available stock
                product.stock -= qty

            db.session.commit()
            flash("Order placed successfully!")

        except Exception:
            db.session.rollback()
            flash("Unable to place order. Please try again.")

        return redirect(url_for("orders"))

    all_customers = Customer.query.order_by(Customer.name).all()
    all_products = Product.query.filter(Product.stock > 0).order_by(Product.name).all()
    all_orders = Order.query.order_by(Order.order_date.desc()).all()

    return render_template(
        "orders.html",
        customers=all_customers,
        products=all_products,
        orders=all_orders
    )


# View individual order details
@app.route("/orders/<int:id>")
def order_details(id):

    order = db.session.get(Order, id)

    if order is None:
        return "Order not found", 404

    return render_template("order_details.html", order=order)


@app.route("/dashboard")
def dashboard():

    # 1. Total revenue
    total_revenue = db.session.query(
        db.func.coalesce(db.func.sum(Order.total_amount), 0)
    ).filter(Order.status == "Completed").scalar()

    # 2. Total orders
    total_orders = Order.query.filter_by(status="Completed").count()

    # 3. Average order value
    average_order_value = (
        total_revenue / total_orders if total_orders else 0
    )

    # 4. Total units sold
    total_units = db.session.query(
        db.func.coalesce(db.func.sum(OrderDetail.quantity), 0)
    ).join(Order).filter(Order.status == "Completed").scalar()

    # 5. Monthly revenue
    monthly_data = db.session.query(
        db.func.strftime("%Y-%m", Order.order_date).label("month"),
        db.func.sum(Order.total_amount).label("revenue")
    ).filter(
        Order.status == "Completed"
    ).group_by(
        "month"
    ).order_by(
        "month"
    ).all()

    # 6. Top-selling products
    top_products = db.session.query(
        Product.name,
        db.func.sum(OrderDetail.quantity).label("units_sold"),
        db.func.sum(
            OrderDetail.quantity * OrderDetail.unit_price
        ).label("revenue")
    ).join(
        OrderDetail,
        Product.product_id == OrderDetail.product_id
    ).join(
        Order,
        OrderDetail.order_id == Order.order_id
    ).filter(
        Order.status == "Completed"
    ).group_by(
        Product.product_id,
        Product.name
    ).order_by(
        db.desc("units_sold")
    ).limit(5).all()

    # 7. Category performance
    category_data = db.session.query(
        Product.category,
        db.func.sum(OrderDetail.quantity).label("units_sold")
    ).join(
        OrderDetail,
        Product.product_id == OrderDetail.product_id
    ).join(
        Order,
        OrderDetail.order_id == Order.order_id
    ).filter(
        Order.status == "Completed"
    ).group_by(
        Product.category
    ).all()

    # 8. Recent orders
    recent_orders = Order.query.order_by(
        Order.order_date.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        total_revenue=total_revenue,
        total_orders=total_orders,
        average_order_value=average_order_value,
        total_units=total_units,
        monthly_data=monthly_data,
        top_products=top_products,
        category_data=category_data,
        recent_orders=recent_orders
    )


# Export sales data to CSV
@app.route("/export/sales")
def export_sales():

    # Retrieve completed orders and their associated details
    sales_data = db.session.query(
        Order,
        Customer,
        OrderDetail,
        Product
    ).join(
        Customer,
        Order.customer_id == Customer.customer_id
    ).join(
        OrderDetail,
        Order.order_id == OrderDetail.order_id
    ).join(
        Product,
        OrderDetail.product_id == Product.product_id
    ).filter(
        Order.status == "Completed"
    ).order_by(
        Order.order_date.desc()
    ).all()

    # Create an in-memory CSV file
    output = io.StringIO()
    writer = csv.writer(output)

    # CSV column headings
    writer.writerow([
        "Order ID",
        "Order Date",
        "Customer Name",
        "Customer Email",
        "Customer City",
        "Product Name",
        "Category",
        "Quantity",
        "Unit Price",
        "Line Revenue",
        "Order Total"
    ])

    # Write sales records
    for order, customer, detail, product in sales_data:

        writer.writerow([
            order.order_id,
            order.order_date.strftime("%d-%m-%Y"),
            customer.name,
            customer.email,
            customer.city,
            product.name,
            product.category,
            detail.quantity,
            detail.unit_price,
            detail.quantity * detail.unit_price,
            order.total_amount
        ])

    # Convert CSV text to downloadable file
    output.seek(0)

    csv_file = io.BytesIO(output.getvalue().encode("utf-8-sig"))

    return send_file(
        csv_file,
        mimetype="text/csv",
        as_attachment=True,
        download_name="retail_sales_report.csv"
    )


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
