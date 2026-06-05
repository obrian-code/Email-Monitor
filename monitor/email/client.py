import imaplib
import email
import logging
import socket
from email.header import decode_header
from typing import Optional


logger = logging.getLogger(__name__)


class EmailClient:
    def __init__(self, server: str, port: int, user: str, password: str, timeout: int = 30):
        self.server = server
        self.port = port
        self.user = user
        self.password = password
        self.timeout = timeout
        self.connection: Optional[imaplib.IMAP4_SSL] = None

    def connect(self) -> None:
        socket.setdefaulttimeout(self.timeout)
        try:
            self.connection = imaplib.IMAP4_SSL(self.server, self.port)
            self.connection.login(self.user, self.password)
            self.connection.select("inbox")
            logger.info(f"Conectado a {self.server}:{self.port} como {self.user}")
        except (imaplib.IMAP4.error, socket.timeout, ConnectionError) as e:
            logger.error(f"Error conectando a {self.server}: {e}")
            raise

    def disconnect(self) -> None:
        if self.connection:
            try:
                self.connection.close()
                self.connection.logout()
            except Exception:
                pass
            finally:
                self.connection = None
                logger.info(f"Desconectado de {self.server}")

    @staticmethod
    def _get_body(msg) -> str:
        parts = []
        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype == "text/plain":
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            charset = part.get_content_charset() or "utf-8"
                            parts.append(payload.decode(charset, errors="ignore"))
                    except Exception:
                        pass
        else:
            try:
                payload = msg.get_payload(decode=True)
                if payload:
                    charset = msg.get_content_charset() or "utf-8"
                    parts.append(payload.decode(charset, errors="ignore"))
            except Exception:
                pass
        return "\n".join(parts)

    def fetch_unseen(self) -> list[dict]:
        if not self.connection:
            raise RuntimeError("No conectado. Llama a connect() primero.")

        status, messages = self.connection.search(None, "(UNSEEN)")
        if status != "OK":
            return []

        emails = []
        for eid in messages[0].split():
            try:
                _, msg_data = self.connection.fetch(eid, "(RFC822)")
                for response in msg_data:
                    if isinstance(response, tuple):
                        msg = email.message_from_bytes(response[1])
                        subject_raw = msg.get("Subject", "")
                        decoded_parts = decode_header(subject_raw)
                        subject_parts = []
                        for part, enc in decoded_parts:
                            if isinstance(part, bytes):
                                subject_parts.append(part.decode(enc or "utf-8", errors="ignore"))
                            else:
                                subject_parts.append(part)
                        subject = " ".join(subject_parts) if subject_parts else ""

                        emails.append({
                            "id": eid.decode(),
                            "from": msg.get("From", ""),
                            "subject": subject,
                            "body": EmailClient._get_body(msg)[:1000],
                            "date": msg.get("Date", ""),
                        })
            except (imaplib.IMAP4.error, socket.timeout) as e:
                logger.error(f"Error fetching email {eid}: {e}")
                continue

        logger.info(f"Se encontraron {len(emails)} correos no leídos")
        return emails

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
