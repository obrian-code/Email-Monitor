import csv
import io

from flask import Blueprint, request, jsonify, session, Response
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
