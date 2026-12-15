from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    category = db.Column(db.String(80), nullable=False)
    price_uzs = db.Column(db.Integer, nullable=False)

    def as_dict(self):
        return {key: getattr(self, key) for key in ("id", "name", "category", "price_uzs")}


class Category(db.Model):
    __tablename__ = "categories"

    key = db.Column(db.Text, primary_key=True)
    name = db.Column(db.String(80), nullable=False)


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (db.CheckConstraint("role IN ('customer', 'admin')"),)

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password_hash = db.Column(db.Text, nullable=False)
    role = db.Column(db.String(8), nullable=False, server_default="customer")


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    total_uzs = db.Column(db.BigInteger, nullable=False)
    items = db.relationship("OrderItem", cascade="all, delete-orphan", order_by="OrderItem.id")


class OrderItem(db.Model):
    __tablename__ = "order_items"
    __table_args__ = (
        db.CheckConstraint("quantity BETWEEN 1 AND 999"),
        db.CheckConstraint("unit_price_uzs >= 0"),
    )

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    product_name = db.Column(db.String(120), nullable=False)
    unit_price_uzs = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
