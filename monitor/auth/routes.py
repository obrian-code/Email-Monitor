import time
from collections import defaultdict

from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from monitor.auth.csrf import csrf_required
from monitor.database.repositories import user_repository

auth_bp = Blueprint("auth", __name__)

_login_attempts: dict[str, list[float]] = defaultdict(list)
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW = 300


def _is_rate_limited(ip: str) -> bool:
    now = time.time()
    attempts = _login_attempts[ip]
    attempts[:] = [t for t in attempts if now - t < LOGIN_WINDOW]
    return len(attempts) >= MAX_LOGIN_ATTEMPTS


def _record_attempt(ip: str) -> None:
    _login_attempts[ip].append(time.time())


@auth_bp.route("/login", methods=["GET", "POST"])
@csrf_required
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        ip = request.remote_addr or "unknown"
        if _is_rate_limited(ip):
            flash("Demasiados intentos. Intenta en 5 minutos.", "danger")
            return render_template("login.html")

        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = user_repository.authenticate(username, password)
        if user:
            if not user.get("is_active", True):
                flash("Cuenta desactivada. Contacta al administrador.", "danger")
                _record_attempt(ip)
                return render_template("login.html")
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            user_repository.update_last_login(user["id"])
            _login_attempts.pop(ip, None)
            next_url = request.args.get("next") or url_for("dashboard.index")
            if next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("dashboard.index"))
        flash("Credenciales inválidas", "danger")
        _record_attempt(ip)

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
