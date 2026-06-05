from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from monitor.database.repositories import user_repository

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = user_repository.authenticate(username, password)
        if user:
            if not user.get("is_active", True):
                flash("Cuenta desactivada. Contacta al administrador.", "danger")
                return render_template("login.html")
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            user_repository.update_last_login(user["id"])
            next_url = request.args.get("next") or url_for("dashboard.index")
            if next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("dashboard.index"))
        flash("Credenciales inválidas", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
