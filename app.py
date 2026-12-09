import os

import click
from flask import Flask, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError

app = Flask(__name__)
db = SQLAlchemy()


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    category = db.Column(db.String(80), nullable=False)
    price_uzs = db.Column(db.Integer, nullable=False)


def configure_database():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        return "Set DATABASE_URL to a PostgreSQL connection URL."

    try:
        url = make_url(database_url)
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg")
        if url.drivername != "postgresql+psycopg":
            return "DATABASE_URL must use PostgreSQL with the psycopg driver."
        app.config["SQLALCHEMY_DATABASE_URI"] = url
        db.init_app(app)
    except (ArgumentError, ValueError):
        return "DATABASE_URL is invalid. Check the format in .env.example."

    return None


database_error = configure_database()


@app.get("/")
def catalogue():
    return render_template("catalogue.html")


@app.get("/cart")
def cart():
    return render_template("cart.html")


@app.get("/api/products")
def products():
    if database_error:
        return jsonify(error="Products are unavailable."), 503

    try:
        rows = db.session.scalars(db.select(Product).order_by(Product.id)).all()
    except SQLAlchemyError:
        app.logger.warning("Could not read the products table.")
        return jsonify(error="Products are unavailable."), 503

    return jsonify([
        {"id": row.id, "name": row.name, "category": row.category, "price_uzs": row.price_uzs}
        for row in rows
    ])


@app.cli.command("seed-products")
def seed_products():
    """Create the products table and insert missing sample products."""
    if database_error:
        raise click.ClickException(database_error)

    samples = [
        {"name": "LED Light", "category": "Lighting", "price_uzs": 249_000},
        {"name": "Tripod", "category": "Supports", "price_uzs": 189_000},
        {"name": "Microphone", "category": "Audio", "price_uzs": 329_000},
    ]
    statement = (
        insert(Product)
        .values(samples)
        .on_conflict_do_nothing(index_elements=[Product.name])
        .returning(Product.id)
    )
    try:
        db.create_all()
        inserted_ids = db.session.scalars(statement).all()
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException(
            "Could not seed products. Check database access and table permissions."
        ) from None

    click.echo(f"Inserted {len(inserted_ids)} sample product(s).")
