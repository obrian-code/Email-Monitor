import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "change-this-secret-in-production")
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///email_monitor.db")

    IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")
    IMAP_PORT = int(os.getenv("IMAP_PORT", 993))
    IMAP_TIMEOUT = int(os.getenv("IMAP_TIMEOUT", 30))
    CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", 30))
    RETRY_INTERVAL = int(os.getenv("RETRY_INTERVAL", 60))
    MAX_RETRY_BACKOFF = int(os.getenv("MAX_RETRY_BACKOFF", 300))

    TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

    SMTP_SERVER = os.getenv("SMTP_SERVER", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
    SMTP_TLS = os.getenv("SMTP_TLS", "true").lower() == "true"
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM = os.getenv("SMTP_FROM", "")
    ALERT_EMAIL_TO = os.getenv("ALERT_EMAIL_TO", "")

    WEBHOOK_URLS = [u.strip() for u in os.getenv("WEBHOOK_URLS", "").split(",") if u.strip()]

    MAX_LOGS = 200
    MAX_LOG_SIZE = 5 * 1024 * 1024
    LOG_BACKUP_COUNT = 5

    MAX_EMAILS_PER_PAGE = 50
    DEFAULT_BOT_STOP_TIMEOUT = 5
