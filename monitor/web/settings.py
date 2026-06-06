from flask import Blueprint, render_template, request, flash, redirect, url_for, session
from monitor.auth.csrf import csrf_required
from monitor.database.repositories import setting_repository
from monitor.database.repositories import audit_repository

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.before_request
def check_auth():
    if "user_id" not in session:
        return redirect(url_for("auth.login", next=request.path))
    from monitor.database.repositories import user_repository
    user = user_repository.get_by_id(session.get("user_id"))
    if not user or user["role"] != "admin":
        flash("Acceso denegado: solo administradores", "danger")
        return redirect(url_for("dashboard.index"))


SETTINGS_FIELDS = [
    ("check_interval", "Intervalo de revisión (segundos)", "number", "30"),
    ("imap_timeout", "Timeout IMAP (segundos)", "number", "30"),
    ("retry_interval", "Intervalo de reintento base (segundos)", "number", "60"),
    ("max_retry_backoff", "Backoff máximo (segundos)", "number", "300"),
    ("max_emails_per_page", "Correos por página", "number", "50"),
    ("telegram_token", "Token de Telegram", "password", ""),
    ("telegram_chat_id", "Chat ID de Telegram", "text", ""),
    ("smtp_server", "Servidor SMTP", "text", ""),
    ("smtp_port", "Puerto SMTP", "number", "587"),
    ("smtp_user", "Usuario SMTP", "text", ""),
    ("smtp_password", "Contraseña SMTP", "password", ""),
    ("alert_email_to", "Email para alertas", "text", ""),
    ("webhook_urls", "URLs de Webhook (separadas por coma)", "text", ""),
    ("date_format", "Formato de fecha (locale = auto, o %d/%m/%Y %H:%M)", "text", "locale"),
]


@settings_bp.route("", methods=["GET", "POST"])
@csrf_required
def list_settings():
    if request.method == "POST":
        for key, _, _, _ in SETTINGS_FIELDS:
            value = request.form.get(key, "").strip()
            setting_repository.set(key, value)

        flash("Configuración guardada exitosamente", "success")
        audit_repository.log(
            user_id=session.get("user_id"),
            username=session.get("username", ""),
            action="update",
            resource="settings",
            details="Updated bot configuration",
            ip_address=request.remote_addr or "",
        )
        return redirect(url_for("settings.list_settings"))

    current = setting_repository.get_all()
    return render_template("settings.html", fields=SETTINGS_FIELDS, current=current, active_page="settings")
