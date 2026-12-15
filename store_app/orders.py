from functools import wraps

from flask import Blueprint, abort, g, jsonify, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from .auth import csrf_required
from .models import Order, OrderItem, Product, db


orders = Blueprint("orders", __name__)


@orders.get("/cart")
def cart():
    return render_template("cart.html")


@orders.get("/orders")
def order_history():
    if g.account is None:
        return redirect(url_for("auth.login"))
    try:
        orders = db.session.scalars(
            db.select(Order)
            .options(db.selectinload(Order.items))
            .where(Order.user_id == g.account.id)
            .order_by(Order.id.desc())
        ).all()
    except SQLAlchemyError:
        abort(503, "Order history is temporarily unavailable.")
    return render_template("orders.html", orders=orders)


def customer_required(view):
    @wraps(view)
    def checked(*args, **kwargs):
        if g.account is None:
            return jsonify(error="Log in to place an order."), 401
        return view(*args, **kwargs)

    return checked


@orders.post("/api/orders")
@customer_required
@csrf_required
def create_order():
    data = request.get_json(silent=True)
    lines = data.get("items") if isinstance(data, dict) else None
    if not isinstance(lines, list):
        return jsonify(error="Send a list of cart items."), 400
    if not lines:
        return jsonify(error="Your cart is empty."), 400
    if len(lines) > 100:
        return jsonify(error="An order can contain up to 100 different products."), 400

    quantities = {}
    for line in lines:
        if not isinstance(line, dict):
            return jsonify(error="Each cart item must contain a product ID and quantity."), 400
        product_id, quantity = line.get("product_id"), line.get("quantity")
        if type(product_id) is not int or not 1 <= product_id <= 2_147_483_647:
            return jsonify(error="Each cart item must have a valid product ID."), 400
        if type(quantity) is not int or not 1 <= quantity <= 999:
            return jsonify(error="Each quantity must be a whole number from 1 to 999."), 400
        if product_id in quantities:
            return jsonify(error="Include each product only once."), 400
        quantities[product_id] = quantity

    try:
        products = db.session.scalars(db.select(Product).where(Product.id.in_(quantities))).all()
        if len(products) != len(quantities):
            return jsonify(error="A product is no longer available. Remove it and try again."), 409
        items = [
            OrderItem(product_name=product.name, unit_price_uzs=product.price_uzs,
                      quantity=quantities[product.id])
            for product in products
        ]
        total = sum(item.unit_price_uzs * item.quantity for item in items)
        order = Order(user_id=g.account.id, total_uzs=total, items=items)
        db.session.add(order)
        db.session.flush()
        order_id = order.id
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not save the order. Please try again."), 503
    return jsonify(id=order_id, total_uzs=total), 201
