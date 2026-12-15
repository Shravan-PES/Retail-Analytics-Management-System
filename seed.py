
from app import app
from models import db, Customer, Product

with app.app_context():

    # Add customers
    customers = [
        Customer(
            name="Rahul Sharma",
            email="rahul@gmail.com",
            phone="9876543210",
            city="Bangalore"
        ),
        Customer(
            name="Priya Nair",
            email="priya@gmail.com",
            phone="9876543211",
            city="Chennai"
        ),
        Customer(
            name="Arjun Rao",
            email="arjun@gmail.com",
            phone="9876543212",
            city="Hyderabad"
        )
    ]

    # Add products
    products = [
        Product(name="Keyboard", category="Electronics",
                price=1200, stock=50),
        Product(name="Mouse", category="Electronics",
                price=600, stock=80),
        Product(name="Monitor", category="Electronics",
                price=12000, stock=20),
        Product(name="Notebook", category="Stationery",
                price=100, stock=200),
        Product(name="Pen", category="Stationery",
                price=20, stock=500)
    ]

    db.session.add_all(customers)
    db.session.add_all(products)

    db.session.commit()

    print("Sample customers and products inserted!")
