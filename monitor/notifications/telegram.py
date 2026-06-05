import logging
import os

import requests
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def _fallback_email(subject: str, message: str) -> None:
    try:
        from monitor.notifications.email_notifier import send_alert
        send_alert(subject, message, "WARNING")
    except Exception as e:
        logger.error("Fallback email also failed: %s", e)


def send_telegram_message(text: str) -> bool:
    if not TELEGRAM_TOKEN or not CHAT_ID:
        logger.warning("Telegram no configurado. No se enviará la notificación.")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
    }

    try:
        response = requests.post(url, json=payload)
        if response.status_code != 200:
            logger.error(f"Error Telegram: {response.text}")
            return False
        return True
    except Exception as e:
        logger.error(f"Excepción Telegram: {e}")
        return False


def notify(email_data: dict, account: dict, category: str) -> None:
    sender = email_data.get("from", "Desconocido")
    subject = email_data.get("subject", "Sin asunto")

    if category == "critical":
        prefix = "🚨 <b>ALERTA CRÍTICA</b>"
    elif category == "high":
        prefix = "💰 <b>PAGO DETECTADO</b>"
    elif category == "client":
        prefix = "🧑‍💼 <b>CLIENTE INTERESADO</b>"
    elif category == "bounce":
        prefix = "🚫 <b>CORREO RECHAZADO</b>"
    else:
        prefix = "📩 <b>Nuevo correo</b>"

    message = (
        f"{prefix}\n\n"
        f"<b>Cuenta:</b> {account['user']}\n"
        f"<b>De:</b> {sender}\n"
        f"<b>Asunto:</b> {subject}"
    )

    logger.info(f"Enviando notificación [{category}] a Telegram")
    ok = send_telegram_message(message)
    if not ok and category in ("critical", "bounce"):
        _fallback_email(f"{category}: {subject}", f"Cuenta: {account['user']}\nDe: {sender}\nAsunto: {subject}")
    return ok
