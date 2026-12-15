import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from .auth import account_by_email
from .models import Product, db
from .products import insert_categories


def backfill_categories():
    names = {}
    existing = db.session.scalars(db.select(Product.category).order_by(Product.id))
    for raw_name in existing:
        name = raw_name.strip()
        if name:
            names.setdefault(name.casefold(), name)
    for name in ("Lighting", "Supports", "Audio"):
        names.setdefault(name.casefold(), name)
    insert_categories(names)


@click.command("init-db")
@with_appcontext
def init_db():
    """Create missing tables and register categories from existing products."""
    if current_app.config["DATABASE_ERROR"]:
        raise click.ClickException(current_app.config["DATABASE_ERROR"])
    try:
        db.create_all()
        backfill_categories()
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException("Could not upgrade the database. Check database access and permissions.") from None
    click.echo("Database tables are ready.")


@click.command("grant-admin")
@click.argument("email")
@with_appcontext
def grant_admin(email):
    """Grant the admin role to an existing registered account."""
    if current_app.config["DATABASE_ERROR"]:
        raise click.ClickException(current_app.config["DATABASE_ERROR"])
    try:
        account = account_by_email(email.strip().lower())
        if account is None:
            raise click.ClickException("No account exists for that email.")
        account.role = "admin"
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException("Could not update the account. Check database access and tables.") from None
    click.echo("Admin role granted.")


@click.command("seed-products")
@with_appcontext
def seed_products():
    """Create the products table and insert missing sample products."""
    if current_app.config["DATABASE_ERROR"]:
        raise click.ClickException(current_app.config["DATABASE_ERROR"])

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
        backfill_categories()
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise click.ClickException(
            "Could not seed products. Check database access and table permissions."
        ) from None

    click.echo(f"Inserted {len(inserted_ids)} sample product(s).")
