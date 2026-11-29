from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user

from inventory import services
from inventory.auth import login_required
from inventory.db import db_conn
from inventory.extensions import login_manager
from inventory.models import User

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    from flask import current_app

    if current_app.config.get("LOGIN_DISABLED"):
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db_conn(current_app.config["DATABASE_PATH"]) as conn:
            row = services.get_user_by_username(conn, username)
            if row and services.verify_password(row, password) and row["is_active"]:
                user = User(row["user_id"], row["username"], row["role"], bool(row["is_active"]))
                login_user(user)
                nxt = request.args.get("next") or url_for("dashboard.index")
                return redirect(nxt)
        flash("Invalid username or password.", "danger")
    return render_template("auth/login.html", title="Sign in")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Signed out.", "success")
    return redirect(url_for("auth.login"))


@login_manager.user_loader
def load_user(user_id: str):
    from flask import current_app

    with db_conn(current_app.config["DATABASE_PATH"]) as conn:
        row = services.get_user_by_id(conn, int(user_id))
        if row and row["is_active"]:
            return User(row["user_id"], row["username"], row["role"], bool(row["is_active"]))
    return None