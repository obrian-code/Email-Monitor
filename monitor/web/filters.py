from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from monitor.auth.decorators import role_required
from monitor.auth.csrf import csrf_required
from monitor.database.repositories import filter_repository
from monitor.database.repositories import audit_repository

filters_bp = Blueprint("filters", __name__, url_prefix="/filters")


@filters_bp.before_request
def check_auth():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))
    from monitor.database.repositories import user_repository
    user = user_repository.get_by_id(session.get("user_id"))
    if not user or user["role"] not in ("admin", "operator"):
        flash("Acceso denegado: permisos insuficientes", "danger")
        return redirect(url_for("dashboard.index"))


@filters_bp.route("")
def list_filters():
    all_filters = filter_repository.get_all()
    grouped = {
        "priority": {"critical": [], "high": [], "client": []},
        "bounce": {"subjects": [], "senders": []},
        "ignore": {"subjects": [], "senders": []},
        "senders": {"trusted": [], "clients": []},
    }
    for f in all_filters:
        cat = f.get("category", "")
        field = f.get("field", "")
        value = f.get("value", "")
        if cat in ("critical", "high", "client") and field == "subject":
            grouped["priority"][cat].append(value)
        elif cat == "bounce":
            if field == "subject":
                grouped["bounce"]["subjects"].append(value)
            elif field == "from":
                grouped["bounce"]["senders"].append(value)
        elif cat == "ignore":
            if field == "subject":
                grouped["ignore"]["subjects"].append(value)
            elif field == "from":
                grouped["ignore"]["senders"].append(value)
        elif cat == "trusted" and field == "from":
            grouped["senders"]["trusted"].append(value)
        elif cat == "clients" and field == "from":
            grouped["senders"]["clients"].append(value)
    return render_template("filters.html", filters=grouped, active_page="filters")


@filters_bp.route("/save", methods=["POST"])
@csrf_required
@role_required("admin")
def save_filters():
    form = request.form
    rules = []

    for cat in ("critical", "high", "client"):
        for val in form.getlist(cat):
            val = val.strip()
            if val:
                rules.append({"category": cat, "field": "subject", "value": val})

    for val in form.getlist("bounce_subjects"):
        val = val.strip()
        if val:
            rules.append({"category": "bounce", "field": "subject", "value": val})
    for val in form.getlist("bounce_senders"):
        val = val.strip()
        if val:
            rules.append({"category": "bounce", "field": "from", "value": val})

    for val in form.getlist("ignore_subjects"):
        val = val.strip()
        if val:
            rules.append({"category": "ignore", "field": "subject", "value": val})
    for val in form.getlist("ignore_senders"):
        val = val.strip()
        if val:
            rules.append({"category": "ignore", "field": "from", "value": val})

    for val in form.getlist("trusted"):
        val = val.strip()
        if val:
            rules.append({"category": "trusted", "field": "from", "value": val})
    for val in form.getlist("clients"):
        val = val.strip()
        if val:
            rules.append({"category": "clients", "field": "from", "value": val})

    created_count = filter_repository.replace_all(rules)

    flash(f"Filtros guardados exitosamente ({created_count} reglas)", "success")
    audit_repository.log(
        user_id=session.get("user_id"),
        username=session.get("username", ""),
        action="save",
        resource="filters",
        details=f"Saved {created_count} filter rules",
        ip_address=request.remote_addr or "",
    )
    return redirect(url_for("filters.list_filters"))
