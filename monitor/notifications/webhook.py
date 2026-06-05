import json
import logging
from urllib.request import Request, urlopen
from urllib.error import URLError

from monitor.core.config import Config

logger = logging.getLogger(__name__)


def _get_webhook_urls() -> list[str]:
    try:
        from monitor.database.repositories import setting_repository
        raw = setting_repository.get("webhook_urls") or ""
        urls = [u.strip() for u in raw.split(",") if u.strip()]
        if urls:
            return urls
    except Exception:
        pass
    return Config.WEBHOOK_URLS


def fire(event: str, payload: dict) -> None:
    urls = _get_webhook_urls()
    if not urls:
        return

    body = json.dumps({"event": event, "data": payload}).encode("utf-8")

    for url in urls:
        try:
            req = Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            req.add_header("User-Agent", "EmailMonitor/1.0")
            resp = urlopen(req, timeout=10)
            logger.debug("Webhook %s -> %s", url, resp.status)
        except URLError as e:
            logger.error("Webhook %s failed: %s", url, e)
        except Exception as e:
            logger.error("Webhook %s error: %s", url, e)


def notify_bounce(account: str, sender: str, subject: str) -> None:
    fire("bounce", {"account": account, "sender": sender, "subject": subject})


def notify_alert(level: str, message: str, account: str) -> None:
    fire("alert", {"level": level, "message": message, "account": account})


def notify_email(category: str, account: str, sender: str, subject: str) -> None:
    fire("email", {"category": category, "account": account, "sender": sender, "subject": subject})
