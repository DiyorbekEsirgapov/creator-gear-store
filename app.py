import os

from flask import Flask
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from store_app.auth import auth
from store_app.cli import grant_admin, init_db, seed_products
from store_app.models import db
from store_app.orders import orders
from store_app.products import products_blueprint


app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or None,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "").lower() in {"1", "true"},
)


def configure_database(app):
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


app.config["DATABASE_ERROR"] = configure_database(app)
app.register_blueprint(auth)
app.register_blueprint(products_blueprint)
app.register_blueprint(orders)

app.cli.add_command(init_db)
app.cli.add_command(grant_admin)
app.cli.add_command(seed_products)
