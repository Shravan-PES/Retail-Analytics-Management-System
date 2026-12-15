
from app import app
from models import db, Customer, Product

with app.app_context():

    print("\n========== CUSTOMERS ==========")

    customers = Customer.query.all()

    for customer in customers:
        print(
            customer.customer_id,
            customer.name,
            customer.email,
            customer.city
        )

    print("\n========== PRODUCTS ==========")

    products = Product.query.all()

    for product in products:
        print(
            product.product_id,
            product.name,
            product.category,
            product.price,
            product.stock
        )
