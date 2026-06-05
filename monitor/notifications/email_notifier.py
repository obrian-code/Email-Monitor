import logging
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from monitor.core.config import Config

logger = logging.getLogger(__name__)


def send_alert(subject: str, message: str, level: str = "ERROR") -> bool:
    if not Config.SMTP_SERVER or not Config.SMTP_USER or not Config.SMTP_PASSWORD:
        logger.warning("SMTP not configured, skipping email alert")
        return False

    msg = MIMEMultipart("alternative")
    msg["From"] = Config.SMTP_FROM or Config.SMTP_USER
    msg["To"] = Config.ALERT_EMAIL_TO or Config.SMTP_USER
    msg["Subject"] = f"[{level}] Email Monitor - {subject}"

    html = f"""\
<html>
<body style="font-family: Arial, sans-serif; background: #1a1a2e; color: #e0e0e0; padding: 20px;">
<div style="max-width: 600px; margin: 0 auto; border: 1px solid #333; border-radius: 8px; padding: 24px; background: #16213e;">
<div style="border-bottom: 2px solid #e94560; padding-bottom: 12px; margin-bottom: 16px;">
<h2 style="color: #e94560; margin: 0;">⚠️ Email Monitor - Alerta</h2>
</div>
<p style="color: #ccc;">{message}</p>
<hr style="border: none; border-top: 1px solid #333;">
<p style="font-size: 12px; color: #666;">
Nivel: <strong>{level}</strong><br>
Hora: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
</p>
</div>
</body>
</html>"""

    msg.attach(MIMEText(message, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP(Config.SMTP_SERVER, Config.SMTP_PORT) as server:
            server.ehlo()
            if Config.SMTP_TLS:
                server.starttls(context=ctx)
                server.ehlo()
            server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
            server.sendmail(Config.SMTP_FROM or Config.SMTP_USER,
                            Config.ALERT_EMAIL_TO or Config.SMTP_USER,
                            msg.as_string())
        logger.info("Email alert sent: %s", subject)
        return True
    except Exception as e:
        logger.error("Failed to send email alert: %s", e)
        return False
