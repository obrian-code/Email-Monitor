import os
import hmac
from functools import wraps

from flask import session, request, abort, flash, redirect, url_for


def generate_csrf_token() -> str:
    if "_csrf_token" not in session:
        session["_csrf_token"] = os.urandom(32).hex()
    return session["_csrf_token"]


def csrf_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if request.method == "POST":
            token = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token")
            expected = session.get("_csrf_token")

            if not expected or not token:
                abort(403)

            if not hmac.compare_digest(str(token), str(expected)):
                abort(403)
        return f(*args, **kwargs)
    return wrapper
