import csv
import io
import logging

from flask import Blueprint, request, jsonify, session, Response

logger = logging.getLogger(__name__)
from monitor.auth.decorators import api_login_required, api_role_required
from monitor.database.repositories import account_repository
from monitor.database.repositories import email_repository
from monitor.database.repositories import bounce_repository
from monitor.database.repositories import alert_repository
from monitor.database.repositories import health_repository
from monitor.services.monitor_service import EmailMonitorService
from monitor.services.account_service import AccountService

api = Blueprint("api", __name__, url_prefix="/api")


@api.before_request
def check_api_auth():
    if "user_id" not in session:
        return jsonify({"error": "authentication_required"}), 401


@api.route("/trends")
def trends():
    daily = email_repository.get_daily_counts(30)
    categories = email_repository.get_categories_count()
    return jsonify({"daily": daily, "categories": categories})


@api.route("/stats")
def stats():
    return jsonify({
        "accounts": account_repository.count(),
        "active_accounts": len(account_repository.get_active()),
        "emails": email_repository.count(),
        "bounces": bounce_repository.count(),
        "unresolved_alerts": alert_repository.count_unresolved(),
        "today_emails": email_repository.get_today_count(),
        "categories": email_repository.get_categories_count(),
    })


@api.route("/accounts")
def accounts():
    return jsonify(account_repository.get_all())


@api.route("/accounts/test", methods=["POST"])
def test_account():
    data = request.get_json() or {}
    result = AccountService.test_connection(
        server=data.get("server", "imap.gmail.com"),
        port=int(data.get("port", 993)),
        user=data.get("user", ""),
        password=data.get("password", ""),
        ssl=data.get("ssl", True),
    )
    return jsonify(result)


@api.route("/emails")
def emails():
    limit = request.args.get("limit", 100, type=int)
    result = email_repository.get_all(limit=limit)
    return jsonify(result)


@api.route("/bounces")
def bounces():
    search = request.args.get("search", "")
    result = bounce_repository.get_all(
        limit=200,
        search=search or None,
    )
    return jsonify(result)


@api.route("/alerts")
def alerts():
    unresolved = request.args.get("unresolved", "false") == "true"
    result = alert_repository.get_all(limit=200, unresolved_only=unresolved)
    return jsonify(result)


@api.route("/health")
def health():
    return jsonify(health_repository.get_summary())


@api.route("/bot/status")
def bot_status():
    monitor = EmailMonitorService()
    return jsonify(monitor.get_status())


@api.route("/bot/start", methods=["POST"])
@api_role_required("admin", "operator")
def bot_start():
    monitor = EmailMonitorService()
    monitor.start()
    return jsonify({"status": "started", "running": monitor.is_running()})


@api.route("/bot/stop", methods=["POST"])
@api_role_required("admin", "operator")
def bot_stop():
    monitor = EmailMonitorService()
    monitor.stop()
    return jsonify({"status": "stopped", "running": monitor.is_running()})


@api.route("/bot/report", methods=["POST"])
@api_role_required("admin", "operator")
def send_report():
    from monitor.notifications.report import send_daily_report
    ok = send_daily_report()
    return jsonify({"sent": ok})


def _csv_response(rows: list[dict], filename: str) -> Response:
    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    data = output.getvalue()
    output.close()
    return Response(
        data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@api.route("/emails/export")
def export_emails():
    rows = email_repository.get_all(limit=10000)
    return _csv_response(rows, "emails.csv")


@api.route("/bounces/export")
def export_bounces():
    rows = bounce_repository.get_all(limit=10000)
    return _csv_response(rows, "bounces.csv")


@api.route("/alerts/export")
def export_alerts():
    rows = alert_repository.get_all(limit=10000)
    return _csv_response(rows, "alerts.csv")


def _dump_table(model_cls) -> list[dict]:
    from monitor.core.database import get_session
    session = get_session()
    try:
        rows = session.query(model_cls).all()
        return [r.to_dict() if hasattr(r, "to_dict") else {c.name: getattr(r, c.name) for c in model_cls.__table__.columns} for r in rows]
    except Exception as e:
        logger.error("Backup dump error: %s", e)
        return []
    finally:
        session.close()


@api.route("/bot/retry", methods=["POST"])
@api_role_required("admin", "operator")
def retry_notifications():
    from monitor.services.monitor_service import EmailMonitorService
    monitor = EmailMonitorService()
    before = len([n for n in monitor.get_state().get("notifications", []) if n["status"] == "failed"])
    monitor.retry_failed_notifications()
    return jsonify({"retried": before})


@api.route("/webhook/test", methods=["POST"])
@api_role_required("admin")
def test_webhook():
    from monitor.notifications.webhook import fire
    data = request.get_json() or {}
    url = data.get("url", "")
    if not url:
        return jsonify({"success": False, "error": "URL requerida"}), 400
    try:
        fire("test", {"message": "Prueba de webhook desde el dashboard"})
        return jsonify({"success": True, "message": f"Webhook enviado a las URLs configuradas"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@api.route("/backup", methods=["GET"])
@api_role_required("admin")
def backup():
    from monitor.database.models import Account, Email, Bounce, Alert, HealthLog, User, Setting
    import json
    data = {
        "version": 2,
        "exported_at": str(__import__("datetime").datetime.now()),
        "users": _dump_table(User),
        "accounts": _dump_table(Account),
        "settings": _dump_table(Setting),
        "emails": _dump_table(Email),
        "bounces": _dump_table(Bounce),
        "alerts": _dump_table(Alert),
        "health": _dump_table(HealthLog),
    }
    return Response(
        json.dumps(data, indent=2, default=str, ensure_ascii=False),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=email_monitor_backup.json"},
    )


@api.route("/backup/restore", methods=["POST"])
@api_role_required("admin")
def restore():
    import json
    from monitor.core.database import get_session
    from monitor.database.models import (
        Account, Email, Bounce, Alert, HealthLog, User, Setting
    )

    file = request.files.get("file")
    if not file:
        return jsonify({"error": "No se envió ningún archivo"}), 400

    try:
        data = json.load(file)
    except Exception as e:
        return jsonify({"error": f"Archivo JSON inválido: {e}"}), 400

    if not isinstance(data, dict) or "version" not in data:
        return jsonify({"error": "Formato de backup inválido"}), 400

    session = get_session()
    try:
        for table_name, model in [
            ("settings", Setting),
            ("users", User),
            ("accounts", Account),
            ("emails", Email),
            ("bounces", Bounce),
            ("alerts", Alert),
            ("health", HealthLog),
        ]:
            rows = data.get(table_name, [])
            if not rows:
                continue
            session.query(model).delete()
            session.flush()
            for row in rows:
                obj = model(**{k: v for k, v in row.items() if hasattr(model, k)})
                session.add(obj)
            logger.info("Restored %d %s", len(rows), table_name)
        session.commit()
        return jsonify({"status": "ok", "message": "Base de datos restaurada exitosamente"})
    except Exception as e:
        session.rollback()
        logger.error("Restore error: %s", e)
        return jsonify({"error": f"Error al restaurar: {e}"}), 500
    finally:
        session.close()
