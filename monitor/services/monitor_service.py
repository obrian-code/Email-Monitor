import copy
import imaplib
import logging
import socket
import threading
import time
from datetime import datetime
from typing import Optional

from monitor.core.config import Config
from monitor.core.database import init_db
from monitor.database.repositories import account_repository
from monitor.database.repositories import alert_repository
from monitor.database.repositories import bounce_repository
from monitor.database.repositories import email_repository
from monitor.database.repositories import filter_repository
from monitor.database.repositories import health_repository
from monitor.database.repositories import setting_repository
from monitor.email.client import EmailClient
from monitor.email.classifier import classify_email
from monitor.notifications.telegram import notify, send_telegram_message
from monitor.notifications.report import send_daily_report
from monitor.notifications.webhook import notify_bounce, notify_alert, notify_email

logger = logging.getLogger(__name__)


def _get_setting(key: str, default: str) -> str:
    return setting_repository.get(key) or default


class BotHandler(logging.Handler):
    def __init__(self, push_log_fn):
        super().__init__()
        self.push_log = push_log_fn

    def emit(self, record: logging.LogRecord) -> None:
        self.push_log(record.levelname, record.getMessage())


class EmailMonitorService:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls) -> "EmailMonitorService":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._data_lock = threading.Lock()
        self.state: dict = {
            "running": False,
            "accounts": {},
            "stats": {
                "total_checked": 0,
                "total_notified": 0,
                "total_bounces": 0,
                "categories": {},
                "started_at": None,
            },
            "logs": [],
            "notifications": [],
        }
        self.MAX_LOGS = 200

    def start(self) -> None:
        with self._data_lock:
            if self._running:
                logger.warning("Monitor service already running")
                return
            self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("Monitor service started")

    def stop(self) -> None:
        self._stop_event.set()
        with self._data_lock:
            self._running = False
        logger.info("Monitor service stopping")

    def is_running(self) -> bool:
        with self._data_lock:
            return self._running

    def get_state(self) -> dict:
        with self._data_lock:
            return copy.deepcopy(self.state)

    def push_log(self, level: str, message: str) -> None:
        with self._data_lock:
            entry = {
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "level": level,
                "message": message,
            }
            self.state["logs"].append(entry)
            if len(self.state["logs"]) > self.MAX_LOGS:
                self.state["logs"] = self.state["logs"][-self.MAX_LOGS:]

    def push_notification(self, notification_type: str, account: str, message: str, status: str = "sent") -> None:
        with self._data_lock:
            entry = {
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": notification_type,
                "account": account,
                "message": message,
                "status": status,
            }
            self.state["notifications"].append(entry)
            if len(self.state["notifications"]) > self.MAX_LOGS:
                self.state["notifications"] = self.state["notifications"][-self.MAX_LOGS:]

    def retry_failed_notifications(self) -> None:
        with self._data_lock:
            failed = [n for n in self.state["notifications"] if n["status"] == "failed"]
            if not failed:
                return
            remaining = [n for n in self.state["notifications"] if n["status"] != "failed"]
            self.state["notifications"] = remaining
        for n in failed:
            msg = n.get("message", "")
            type_ = n.get("type", "")
            account = n.get("account", "")
            logger.info("Retrying notification [%s] for %s", type_, account)
            ok = send_telegram_message(f"🔄 Reintento - {type_}: {msg[:200]}")
            self.push_notification(type_, account, f"Retry: {msg}", "sent" if ok else "failed")
            if not ok:
                time.sleep(2)

    def get_status(self) -> dict:
        with self._data_lock:
            return {
                "running": self._running,
                "accounts": dict(self.state.get("accounts", {})),
            }

    def _run(self) -> None:
        logging.getLogger().addHandler(BotHandler(self.push_log))

        init_db()

        with self._data_lock:
            self.state["running"] = True
            self.state["stats"]["started_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        clients: dict[str, EmailClient] = {}
        last_retry: dict[str, float] = {}
        retry_count: dict[str, int] = {}
        last_report_day = datetime.now().day

        logger.info("Monitor loop started")

        while not self._stop_event.is_set():
            accounts = account_repository.get_active()
            rules = filter_repository.get_as_rules()

            for acc in accounts:
                user: str = acc["user"]

                with self._data_lock:
                    self.state["accounts"].setdefault(user, {
                        "status": "disconnected",
                        "last_check": None,
                        "error": None,
                        "emails_today": 0,
                    })

                if user not in clients:
                    now = time.time()
                    rc = retry_count.get(user, 0)
                    retry_interval = int(_get_setting("retry_interval", str(Config.RETRY_INTERVAL)))
                    max_backoff = int(_get_setting("max_retry_backoff", str(Config.MAX_RETRY_BACKOFF)))
                    wait = min(retry_interval * (2 ** rc), max_backoff)
                    if now - last_retry.get(user, 0.0) < wait:
                        continue

                    try:
                        start = time.time()
                        client = EmailClient(
                            server=acc.get("server", Config.IMAP_SERVER),
                            port=acc.get("port", Config.IMAP_PORT),
                            user=user,
                            password=acc["password"],
                            timeout=int(_get_setting("imap_timeout", str(Config.IMAP_TIMEOUT))),
                        )
                        client.connect()
                        latency = int((time.time() - start) * 1000)
                        clients[user] = client
                        with self._data_lock:
                            self.state["accounts"][user]["status"] = "connected"
                            self.state["accounts"][user]["error"] = None
                        retry_count[user] = 0
                        logger.info("Connected to %s (%dms)", user, latency)
                        health_repository.log(acc["id"], "connected", latency)
                    except (imaplib.IMAP4.error, socket.timeout, ConnectionError, OSError) as e:
                        with self._data_lock:
                            self.state["accounts"][user]["status"] = "error"
                            self.state["accounts"][user]["error"] = str(e)
                        retry_count[user] = min(rc + 1, 10)
                        last_retry[user] = time.time()
                        logger.error("Connection failed for %s: %s", user, e)
                        alert_repository.create("ERROR", f"Connection failed: {user} - {e}", user)
                        health_repository.log(acc["id"], "error", error_message=str(e))
                        notify_alert("ERROR", f"Connection failed: {user} - {e}", user)
                        msg = f"⚠️ Fallo de conexion: {user}\n{str(e)}"
                        ok = send_telegram_message(msg)
                        self.push_notification("error", user, f"Connection failed: {e}", "sent" if ok else "failed")
                        continue

                try:
                    emails = clients[user].fetch_unseen()
                    with self._data_lock:
                        self.state["accounts"][user]["last_check"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        self.state["accounts"][user]["status"] = "connected"
                    logger.info("%s -> emails found: %d", user, len(emails))

                    for email_data in emails:
                        with self._data_lock:
                            self.state["stats"]["total_checked"] += 1

                        uid = email_data.get("id", "")
                        if email_repository.exists(uid, acc["id"]):
                            continue

                        category = classify_email(email_data, rules)

                        if category == "ignore":
                            logger.debug("Ignored: %s", email_data.get("subject", ""))
                            continue

                        email_repository.save(
                            uid=uid,
                            account_id=acc["id"],
                            sender=email_data.get("from", ""),
                            subject=email_data.get("subject", ""),
                            body=email_data.get("body", ""),
                            received_at=datetime.utcnow(),
                            category=category,
                        )

                        if category == "bounce":
                            bounce_repository.save(
                                uid=uid,
                                account_id=acc["id"],
                                sender=email_data.get("from", ""),
                                subject=email_data.get("subject", ""),
                            )
                            with self._data_lock:
                                self.state["stats"]["total_bounces"] += 1
                            alert_repository.create(
                                "WARNING",
                                f"Bounce detected on {user}: {email_data.get('subject', '')}",
                                user,
                            )
                            notify_bounce(user, email_data.get("from", ""), email_data.get("subject", ""))
                            logger.warning("BOUNCE: %s", email_data.get("subject", ""))

                        with self._data_lock:
                            self.state["stats"]["total_notified"] += 1
                            self.state["stats"]["categories"][category] = \
                                self.state["stats"]["categories"].get(category, 0) + 1
                            self.state["accounts"][user]["emails_today"] = \
                                self.state["accounts"][user].get("emails_today", 0) + 1

                        logger.info("Detected [%s]: %s", category, email_data.get("subject", ""))
                        ok = notify(email_data, acc, category)
                        self.push_notification(category, user, f"{email_data.get('subject', '')}", "sent" if ok else "failed")
                        notify_email(category, user, email_data.get("from", ""), email_data.get("subject", ""))

                except (imaplib.IMAP4.abort, ConnectionError, OSError) as e:
                    logger.warning("Connection lost with %s: %s", user, e)
                    clients.pop(user, None)
                    with self._data_lock:
                        self.state["accounts"][user]["status"] = "disconnected"
                    retry_count[user] = min(retry_count.get(user, 0) + 1, 10)
                    last_retry[user] = time.time()
                    alert_repository.create("WARNING", f"Connection lost: {user}", user)
                    msg = f"⚠️ Conexion perdida: {user}\n{str(e)}"
                    ok = send_telegram_message(msg)
                    self.push_notification("warning", user, f"Connection lost: {e}", "sent" if ok else "failed")
                except Exception as e:
                    logger.error("Error checking %s: %s", user, e)
                    clients.pop(user, None)
                    with self._data_lock:
                        self.state["accounts"][user]["status"] = "error"
                        self.state["accounts"][user]["error"] = str(e)
                    retry_count[user] = min(retry_count.get(user, 0) + 1, 10)
                    last_retry[user] = time.time()
                    msg = f"🚨 Error inesperado: {user}\n{str(e)}"
                    ok = send_telegram_message(msg)
                    self.push_notification("error", user, f"Unexpected error: {e}", "sent" if ok else "failed")

            today = datetime.now().day
            if today != last_report_day:
                last_report_day = today
                try:
                    ok = send_daily_report()
                    self.push_notification("report", "system", "Daily report sent", "sent" if ok else "failed")
                except Exception as e:
                    logger.error("Failed to send daily report: %s", e)

            check_interval = int(_get_setting("check_interval", str(Config.CHECK_INTERVAL)))
            self._stop_event.wait(check_interval)

        with self._data_lock:
            self.state["running"] = False
        for client in clients.values():
            try:
                client.disconnect()
            except Exception:
                pass
        logger.info("Monitor loop stopped")
