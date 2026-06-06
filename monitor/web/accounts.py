from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from monitor.auth.decorators import role_required
from monitor.auth.csrf import csrf_required
from monitor.database.repositories import account_repository
from monitor.database.repositories import audit_repository
from monitor.database.repositories import health_repository
from monitor.database.repositories import user_repository
from monitor.services.account_service import AccountService

accounts = Blueprint("accounts", __name__, url_prefix="/accounts")


@accounts.before_request
def check_auth():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))
    user = user_repository.get_by_id(session.get("user_id"))
    if not user or user["role"] not in ("admin", "operator"):
        flash("Acceso denegado: permisos insuficientes", "danger")
        return redirect(url_for("dashboard.index"))


@accounts.route("")
def list_accounts():
    account_list = AccountService.get_all()
    health_rows = health_repository.get_summary()
    health_by_user = {}
    for h in health_rows:
        acc_id = h.get("account_id")
        acc = next((a for a in account_list if a["id"] == acc_id), None)
        if acc:
            health_by_user[acc["user"]] = {
                "status": h.get("status", "unknown"),
                "latency_ms": h.get("latency_ms"),
                "last_check": h.get("checked_at"),
            }
    return render_template("accounts.html", accounts=account_list, health=health_by_user, active_page="accounts")


@accounts.route("/new", methods=["GET", "POST"])
@csrf_required
def create_account():
    if request.method == "POST":
        data = {
            "name": request.form.get("name", ""),
            "user": request.form.get("user", ""),
            "password": request.form.get("password", ""),
            "server": request.form.get("server", "imap.gmail.com"),
            "port": int(request.form.get("port", 993)),
            "ssl": request.form.get("ssl", "true") == "true",
            "active": request.form.get("active", "true") == "true",
        }
        try:
            account = AccountService.create(**data)
            flash("Cuenta creada exitosamente", "success")
            audit_repository.log(
                user_id=session.get("user_id"),
                username=session.get("username", ""),
                action="create",
                resource="account",
                resource_id=account["id"],
                details=f"Created account {data['user']}",
                ip_address=request.remote_addr or "",
            )
            return redirect(url_for("accounts.list_accounts"))
        except Exception as e:
            flash(f"Error al crear cuenta: {e}", "danger")
    return render_template("account_form.html", account=None)


@accounts.route("/<int:aid>/edit", methods=["GET", "POST"])
@csrf_required
def edit_account(aid: int):
    account = account_repository.get_by_id(aid)
    if not account:
        flash("Cuenta no encontrada", "danger")
        return redirect(url_for("accounts.list_accounts"))

    if request.method == "POST":
        data = {
            "name": request.form.get("name", ""),
            "user": request.form.get("user", ""),
            "password": request.form.get("password", ""),
            "server": request.form.get("server", "imap.gmail.com"),
            "port": int(request.form.get("port", 993)),
            "ssl": request.form.get("ssl", "true") == "true",
            "active": request.form.get("active", "true") == "true",
        }
        data = {k: v for k, v in data.items() if v or k != "password"}
        try:
            AccountService.update(aid, **data)
            flash("Cuenta actualizada exitosamente", "success")
            return redirect(url_for("accounts.list_accounts"))
        except Exception as e:
            flash(f"Error al actualizar cuenta: {e}", "danger")

    return render_template("account_form.html", account=account)


@accounts.route("/<int:aid>/delete", methods=["POST"])
@csrf_required
@role_required("admin")
def delete_account(aid: int):
    account = account_repository.get_by_id(aid)
    if not account:
        flash("Cuenta no encontrada", "danger")
        return redirect(url_for("accounts.list_accounts"))

    try:
        AccountService.delete(aid)
        flash("Cuenta eliminada exitosamente", "success")
        audit_repository.log(
            user_id=session.get("user_id"),
            username=session.get("username", ""),
            action="delete",
            resource="account",
            resource_id=aid,
            details=f"Deleted account {account.get('user', '')}",
            ip_address=request.remote_addr or "",
        )
    except Exception as e:
        flash(f"Error al eliminar cuenta: {e}", "danger")

    return redirect(url_for("accounts.list_accounts"))


@accounts.route("/<int:aid>/test", methods=["POST"])
def test_account(aid: int):
    account = account_repository.get_by_id(aid)
    if not account:
        return jsonify({"success": False, "error": "Account not found"}), 404

    result = AccountService.test_connection(
        server=account["server"],
        port=account["port"],
        user=account["user"],
        password=account["password"],
        ssl=account.get("ssl", True),
    )
    return jsonify(result)
