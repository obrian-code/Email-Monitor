from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from monitor.auth.decorators import role_required
from monitor.auth.csrf import csrf_required
from monitor.services.auth_service import AuthService
from monitor.database.repositories import audit_repository

users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.before_request
def check_auth():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))
    from monitor.database.repositories import user_repository
    user = user_repository.get_by_id(session.get("user_id"))
    if not user or user["role"] != "admin":
        flash("Acceso denegado: solo administradores", "danger")
        return redirect(url_for("dashboard.index"))


@users_bp.route("")
def list_users():
    users = AuthService.get_all_users()
    return render_template("users.html", users=users)


@users_bp.route("/new", methods=["GET", "POST"])
@csrf_required
def create_user():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "readonly")

        if not username or not password:
            flash("Usuario y contraseña requeridos", "danger")
            return render_template("user_form.html", user={})

        try:
            AuthService.create_user(username=username, password=password, role=role)
            flash(f"Usuario {username} creado exitosamente", "success")
            audit_repository.log(
                user_id=session.get("user_id"),
                username=session.get("username", ""),
                action="create", resource="users",
                details=f"Created user {username} (role={role})",
                ip_address=request.remote_addr or "",
            )
            return redirect(url_for("users.list_users"))
        except Exception as e:
            flash(f"Error al crear usuario: {e}", "danger")

    return render_template("user_form.html", user={})


@users_bp.route("/<int:uid>/edit", methods=["GET", "POST"])
@csrf_required
def edit_user(uid):
    user = AuthService.get_user_by_id(uid)
    if not user:
        flash("Usuario no encontrado", "danger")
        return redirect(url_for("users.list_users"))

    if request.method == "POST":
        data = {}
        role = request.form.get("role", "")
        if role and role != user["role"]:
            data["role"] = role
        password = request.form.get("password", "")
        if password:
            from werkzeug.security import generate_password_hash
            data["password_hash"] = generate_password_hash(password)
        is_active = request.form.get("is_active") == "on"
        if is_active != user.get("is_active", True):
            data["is_active"] = is_active

        if data:
            AuthService.update_user(uid, **data)
            flash("Usuario actualizado", "success")
            audit_repository.log(
                user_id=session.get("user_id"),
                username=session.get("username", ""),
                action="update", resource="users", resource_id=uid,
                details=f"Updated user {user['username']}: {list(data.keys())}",
                ip_address=request.remote_addr or "",
            )
        return redirect(url_for("users.list_users"))

    return render_template("user_form.html", user=user)


@users_bp.route("/<int:uid>/delete", methods=["POST"])
@csrf_required
def delete_user(uid):
    current = AuthService.get_user_by_id(session.get("user_id"))
    target = AuthService.get_user_by_id(uid)
    if not target:
        flash("Usuario no encontrado", "danger")
        return redirect(url_for("users.list_users"))
    if current and current["id"] == uid:
        flash("No puedes eliminarte a ti mismo", "danger")
        return redirect(url_for("users.list_users"))

    AuthService.delete_user(uid)
    flash(f"Usuario {target['username']} eliminado", "success")
    audit_repository.log(
        user_id=session.get("user_id"),
        username=session.get("username", ""),
        action="delete", resource="users", resource_id=uid,
        details=f"Deleted user {target['username']}",
        ip_address=request.remote_addr or "",
    )
    return redirect(url_for("users.list_users"))
