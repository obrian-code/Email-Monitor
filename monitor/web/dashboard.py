from flask import Blueprint, render_template, request
from monitor.auth.decorators import login_required
from monitor.database.repositories import account_repository
from monitor.database.repositories import email_repository
from monitor.database.repositories import bounce_repository
from monitor.database.repositories import alert_repository
from monitor.database.repositories import health_repository
from monitor.services.monitor_service import EmailMonitorService

dashboard = Blueprint("dashboard", __name__, url_prefix="/")


@dashboard.route("/")
@login_required
def index():
    accounts = account_repository.get_all()
    account_map = {a["id"]: a for a in accounts}

    total_emails = email_repository.count()
    total_bounces = bounce_repository.count()
    unresolved_alerts = alert_repository.count_unresolved()
    today_emails = email_repository.get_today_count()
    categories = email_repository.get_categories_count()

    stats = {
        "total_accounts": len(accounts),
        "active_accounts": sum(1 for a in accounts if a.get("active")),
        "total_emails": total_emails,
        "total_bounces": total_bounces,
        "alerts_unresolved": unresolved_alerts,
        "today_emails": today_emails,
        "categories": categories,
    }

    raw_health = health_repository.get_summary()
    health = []
    for h in raw_health:
        acc = account_map.get(h.get("account_id"))
        health.append({
            "user": acc["user"] if acc else h.get("account_email", "?"),
            "status": h.get("status", "unknown"),
            "latency_ms": h.get("latency_ms"),
            "last_check": h.get("checked_at"),
        })

    if not health:
        for a in accounts:
            health.append({
                "user": a["user"],
                "status": "unknown",
                "latency_ms": None,
                "last_check": None,
            })

    recent_alerts = alert_repository.get_all(limit=5, unresolved_only=True)
    monitor = EmailMonitorService()
    monitor_state = monitor.get_state()

    return render_template(
        "index.html",
        state=monitor_state,
        stats=stats,
        health=health,
        alerts=recent_alerts,
        active_page="dashboard",
    )


@dashboard.route("/logs")
@login_required
def logs():
    level = request.args.get("level", "")
    monitor = EmailMonitorService()
    state = monitor.get_state()
    all_logs = state.get("logs", [])

    if level:
        filtered = [log for log in all_logs if log["level"] == level.upper()]
    else:
        filtered = all_logs

    return render_template("logs.html", logs=filtered, current_level=level, active_page="logs")


@dashboard.route("/bounces")
@login_required
def bounces():
    search = request.args.get("search", "")
    page = request.args.get("page", 1, type=int)
    per_page = 50
    bounce_list = bounce_repository.get_all(
        limit=per_page,
        offset=(page - 1) * per_page,
        search=search or None,
    )
    total = bounce_repository.count(search=search or None)
    total_pages = max(1, (total + per_page - 1) // per_page)
    return render_template("bounces.html", bounces=bounce_list, search=search,
                           page=page, total=total, total_pages=total_pages, active_page="bounces")


@dashboard.route("/notifications")
@login_required
def notifications():
    type_filter = request.args.get("type", "").lower()
    monitor = EmailMonitorService()
    state = monitor.get_state()
    all_notifications = state.get("notifications", [])

    if type_filter:
        filtered = [n for n in all_notifications if n.get("type", "").lower() == type_filter]
    else:
        filtered = all_notifications

    counts = {"total": len(all_notifications)}
    for n in all_notifications:
        t = n.get("type", "normal")
        counts[t] = counts.get(t, 0) + 1

    return render_template("notifications.html", notifications=filtered, current_type=type_filter, counts=counts, active_page="notifications")
