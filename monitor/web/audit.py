from flask import Blueprint, render_template, request, redirect, url_for, session
from monitor.database.repositories import audit_repository

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")


@audit_bp.before_request
def check_auth():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))
    from monitor.database.repositories import user_repository
    user = user_repository.get_by_id(session.get("user_id"))
    if not user or user["role"] != "admin":
        return redirect(url_for("dashboard.index"))


@audit_bp.route("")
def list_audit():
    limit = request.args.get("limit", 200, type=int)
    entries = audit_repository.get_recent(limit=limit)
    return render_template("audit.html", entries=entries, active_page="audit")
