import logging
from datetime import datetime

from monitor.database.repositories import account_repository
from monitor.database.repositories import email_repository
from monitor.database.repositories import bounce_repository
from monitor.database.repositories import alert_repository
from monitor.notifications.telegram import send_telegram_message

logger = logging.getLogger(__name__)


def generate_summary() -> str:
    accounts = account_repository.get_all()
    active = [a for a in accounts if a.get("active")]
    total_emails = email_repository.count()
    today = email_repository.get_today_count()
    bounces = bounce_repository.count()
    alerts = alert_repository.count_unresolved()
    categories = email_repository.get_categories_count()

    lines = [
        f"📊 <b>Resumen diario</b>",
        f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        f"📧 <b>Cuentas:</b> {len(active)} activas de {len(accounts)}",
        f"📨 <b>Correos totales:</b> {total_emails}",
        f"📥 <b>Correos hoy:</b> {today}",
        f"🚫 <b>Rebotes:</b> {bounces}",
        f"⚠️ <b>Alertas pendientes:</b> {alerts}",
    ]

    if categories:
        lines.append("")
        lines.append("📂 <b>Categorías:</b>")
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            lines.append(f"  • {cat}: {count}")

    return "\n".join(lines)


def send_daily_report() -> bool:
    summary = generate_summary()
    logger.info("Enviando reporte diario por Telegram")
    return send_telegram_message(summary)
