from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from monitor.auth.decorators import role_required
from monitor.auth.csrf import csrf_required
from monitor.database.repositories import alert_repository
from monitor.database.repositories import audit_repository

alerts = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts.before_request
def check_login():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))


@alerts.route("")
def list_alerts():
    unresolved_only = request.args.get("unresolved", "false") == "true"
    page = request.args.get("page", 1, type=int)
    per_page = 50
    alert_list = alert_repository.get_all(
        limit=per_page,
        offset=(page - 1) * per_page,
        unresolved_only=unresolved_only,
    )
    total = alert_repository.count(unresolved_only=unresolved_only)
    total_pages = max(1, (total + per_page - 1) // per_page)
    return render_template("alerts.html", alerts=alert_list, unresolved_only=unresolved_only,
                           page=page, total=total, total_pages=total_pages, active_page="alerts")


@alerts.route("/<int:aid>/resolve", methods=["POST"])
@csrf_required
@role_required("admin", "operator")
def resolve_alert(aid: int):
    success = alert_repository.resolve(
        aid,
        resolved_by=session.get("username", ""),
    )
    if success:
        flash("Alerta resuelta exitosamente", "success")
        audit_repository.log(
            user_id=session.get("user_id"),
            username=session.get("username", ""),
            action="resolve",
            resource="alert",
            resource_id=aid,
            details=f"Resolved alert #{aid}",
            ip_address=request.remote_addr or "",
        )
    else:
        flash("No se pudo resolver la alerta", "danger")
    return redirect(url_for("alerts.list_alerts"))
