from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from monitor.auth.decorators import login_required, role_required
from monitor.database.repositories import alert_repository
from monitor.database.repositories import audit_repository

alerts = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts.before_request
def check_login():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))


@alerts.route("")
def list_alerts():
    unresolved_only = request.args.get("unresolved_only", "false") == "true"
    alert_list = alert_repository.get_all(
        limit=200,
        unresolved_only=unresolved_only,
    )
    return render_template("alerts.html", alerts=alert_list, unresolved_only=unresolved_only)


@alerts.route("/<int:aid>/resolve", methods=["POST"])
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
