from flask import Blueprint, abort, current_app, jsonify, render_template, request
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .auth import admin_required, csrf_required
from .models import Category, Product, db


products_blueprint = Blueprint("products", __name__)


@products_blueprint.get("/")
def catalogue():
    return render_template("catalogue.html")


@products_blueprint.get("/api/products")
def products():
    if current_app.config["DATABASE_ERROR"]:
        return jsonify(error="Products are unavailable."), 503

    try:
        rows = db.session.scalars(db.select(Product).order_by(Product.id)).all()
    except SQLAlchemyError:
        current_app.logger.warning("Could not read the products table.")
        return jsonify(error="Products are unavailable."), 503

    return jsonify([row.as_dict() for row in rows])


@products_blueprint.get("/admin/products")
@admin_required
def admin_products():
    try:
        rows = db.session.scalars(db.select(Product).order_by(Product.id)).all()
        categories = db.session.scalars(db.select(Category).order_by(Category.key)).all()
    except SQLAlchemyError:
        abort(503, "Products are temporarily unavailable.")
    return render_template("admin_products.html", products=rows, categories=categories)


@products_blueprint.post("/api/products")
@admin_required
@csrf_required
def create_product():
    return save_product(Product(), 201)


@products_blueprint.put("/api/products/<int:product_id>")
@admin_required
@csrf_required
def update_product(product_id):
    return save_product(find_product(product_id), 200)


@products_blueprint.delete("/api/products/<int:product_id>")
@admin_required
@csrf_required
def delete_product(product_id):
    product = find_product(product_id)
    try:
        db.session.delete(product)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not delete the product."), 503
    return "", 204


def find_product(product_id):
    if product_id > 2_147_483_647:
        abort(404)
    try:
        product = db.session.get(Product, product_id)
    except SQLAlchemyError:
        abort(503, "Products are temporarily unavailable.")
    if product is None:
        abort(404)
    return product


def save_product(product, status):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send a JSON object with the product details."), 400
    name = data.get("name")
    category = data.get("category")
    price = data.get("price_uzs")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120 or "\0" in name:
        return jsonify(error="Enter a product name of 1 to 120 characters."), 400
    if not isinstance(category, str) or not 1 <= len(category.strip()) <= 80 or "\0" in category:
        return jsonify(error="Enter a category of 1 to 80 characters."), 400
    if type(price) is not int or not 0 <= price <= 2_147_483_647:
        return jsonify(error="Enter a whole UZS price from 0 to 2,147,483,647."), 400

    try:
        category = category.strip()
        insert_categories({category.casefold(): category})
        product.name = name.strip()
        product.category = db.session.get(Category, category.casefold()).name
        product.price_uzs = price
        db.session.add(product)
        db.session.flush()
        payload = product.as_dict()
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        if getattr(error.orig, "sqlstate", None) == "23505":
            return jsonify(error="A product with that name already exists."), 409
        return jsonify(error="Could not save the product."), 503
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(error="Could not save the product."), 503
    return jsonify(payload), status


def insert_categories(names):
    if names:
        statement = insert(Category).values([
            {"key": key, "name": names[key]} for key in sorted(names)
        ])
        db.session.execute(statement.on_conflict_do_nothing(index_elements=[Category.key]))
