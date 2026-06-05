from functools import wraps
from typing import Any, Callable

from flask import session, redirect, url_for, request, jsonify, flash

from monitor.database.repositories import user_repository


def login_required(f: Callable) -> Callable:
    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if "user_id" not in session:
            return redirect(url_for("auth.login", next=request.path))
        return f(*args, **kwargs)
    return wrapper


def role_required(*roles: str) -> Callable:
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user = user_repository.get_by_id(session.get("user_id"))
            if not user or user["role"] not in roles:
                flash("Acceso denegado: permisos insuficientes", "danger")
                return redirect(url_for("dashboard.index"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def api_login_required(f: Callable) -> Callable:
    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if "user_id" not in session:
            return jsonify({"error": "authentication_required"}), 401
        return f(*args, **kwargs)
    return wrapper


def api_role_required(*roles: str) -> Callable:
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user = user_repository.get_by_id(session.get("user_id"))
            if not user or user["role"] not in roles:
                return jsonify({"error": "insufficient_permissions"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator
