import re
import secrets
from functools import wraps

from flask import Blueprint, abort, current_app, g, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from .models import User, db


auth = Blueprint("auth", __name__)


@auth.before_app_request
def load_account():
    g.account = None
    user_id = session.get("user_id")
    if user_id is not None and not current_app.config["DATABASE_ERROR"]:
        try:
            g.account = db.session.get(User, user_id)
        except SQLAlchemyError:
            current_app.logger.warning("Could not look up the signed-in account.")


@auth.app_template_global()
def csrf_token():
    if not current_app.secret_key:
        abort(503, "Set SECRET_KEY to enable account features.")
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def csrf_required(view):
    @wraps(view)
    def checked(*args, **kwargs):
        expected = session.get("_csrf")
        supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        if not expected or not supplied.isascii() or not secrets.compare_digest(expected, supplied):
            if request.path.startswith("/api/"):
                return jsonify(error="Missing or invalid CSRF token."), 400
            abort(400, "Missing or invalid CSRF token.")
        return view(*args, **kwargs)

    return checked


def admin_required(view):
    @wraps(view)
    def checked(*args, **kwargs):
        if g.account is None or g.account.role != "admin":
            status = 401 if g.account is None else 403
            if request.path.startswith("/api/"):
                return jsonify(error="Administrator access required."), status
            if status == 401:
                return redirect(url_for("auth.login"))
            abort(403)
        return view(*args, **kwargs)

    return checked


def account_by_email(email):
    return db.session.scalar(db.select(User).where(User.email == email))


@auth.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("account.html", registering=True)
    return register_account()


@csrf_required
def register_account():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    if len(email) > 254 or "\0" in email or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return render_template("account.html", registering=True, error="Enter a valid email address."), 400
    if not 8 <= len(password) <= 128:
        return render_template("account.html", registering=True, error="Use 8 to 128 password characters."), 400
    if current_app.config["DATABASE_ERROR"]:
        abort(503, "Accounts are temporarily unavailable.")
    try:
        db.session.add(User(email=email, password_hash=generate_password_hash(password)))
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        if getattr(error.orig, "sqlstate", None) != "23505":
            abort(503, "Accounts are temporarily unavailable.")
        return render_template("account.html", registering=True, error="That email is already registered."), 409
    except SQLAlchemyError:
        db.session.rollback()
        abort(503, "Accounts are temporarily unavailable.")
    return redirect(url_for("auth.login"), code=303)


@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("account.html", registering=False)
    return start_session()


@csrf_required
def start_session():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    if current_app.config["DATABASE_ERROR"]:
        abort(503, "Accounts are temporarily unavailable.")
    try:
        account = account_by_email(email) if len(email) <= 254 and "\0" not in email else None
    except SQLAlchemyError:
        abort(503, "Accounts are temporarily unavailable.")
    if account is None or len(password) > 128 or not check_password_hash(account.password_hash, password):
        return render_template("account.html", registering=False, error="Incorrect email or password."), 401
    session.clear()
    session["user_id"] = account.id
    return redirect(url_for("products.catalogue"), code=303)


@auth.post("/logout")
@csrf_required
def logout():
    session.clear()
    return redirect(url_for("products.catalogue"), code=303)
