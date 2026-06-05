from flask import Blueprint, request, jsonify, session
from monitor.auth.decorators import api_login_required, api_role_required
from monitor.database.repositories import account_repository
from monitor.database.repositories import email_repository
from monitor.database.repositories import bounce_repository
from monitor.database.repositories import alert_repository
from monitor.database.repositories import health_repository
from monitor.services.monitor_service import EmailMonitorService

api = Blueprint("api", __name__, url_prefix="/api")


@api.before_request
def check_api_auth():
    if "user_id" not in session:
        return jsonify({"error": "authentication_required"}), 401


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
