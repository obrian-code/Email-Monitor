from flask import Blueprint, render_template, session, redirect, url_for
from monitor.auth.decorators import login_required
from monitor.database.repositories import account_repository
from monitor.database.repositories import health_repository

health = Blueprint("health", __name__, url_prefix="/health")


@health.before_request
def check_login():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))


@health.route("")
def index():
    accounts = {a["id"]: a for a in account_repository.get_all()}
    raw = health_repository.get_summary()
    health_list = []
    for h in raw:
        acc = accounts.get(h.get("account_id"))
        health_list.append({
            "user": acc["user"] if acc else h.get("account_email", "?"),
            "status": h.get("status", "unknown"),
            "latency_ms": h.get("latency_ms"),
            "last_check": h.get("checked_at"),
            "active": acc["active"] if acc else False,
        })
    if not health_list:
        for a in accounts.values():
            health_list.append({
                "user": a["user"],
                "status": "unknown",
                "latency_ms": None,
                "last_check": None,
                "active": a.get("active", True),
            })
    return render_template("health.html", health=health_list)
