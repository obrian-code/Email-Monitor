import logging


logger = logging.getLogger(__name__)


BOUNCE_SUBJECTS = ["undelivered", "mail delivery failed", "bounce", "delivery failure", "rejected", "returned mail"]
BOUNCE_SENDERS = ["mailer-daemon", "postmaster"]
IGNORE_SUBJECTS = ["spam", "promocion", "newsletter", "oferta"]
IGNORE_SENDERS = ["no-reply", "noreply", "marketing"]
CRITICAL_KEYWORDS = ["error", "fallo", "urgente", "critical", "rechazado", "bloqueado"]
HIGH_SENDERS = ["banco", "paypal", "stripe", "notificaciones"]
HIGH_SUBJECTS = ["pago", "transferencia", "factura", "deposito", "comprobante"]
CLIENT_SENDERS = ["cliente", "ventas", "contacto"]
CLIENT_SUBJECTS = ["cotizacion", "consulta", "interesado", "compra"]


def _check_rules(email_data: dict, rules: list[dict]) -> bool:
    subject = email_data.get("subject", "").lower()
    sender = email_data.get("from", "").lower()

    for rule in rules:
        field = rule.get("field", "")
        value = rule.get("value", "").lower()

        if field == "subject":
            if value in subject:
                return True
        elif field in ("from", "sender"):
            if value in sender:
                return True

    return False


def _check_defaults(email_data: dict, subjects: list[str], senders: list[str]) -> bool:
    subject = email_data.get("subject", "").lower()
    sender = email_data.get("from", "").lower()

    if any(word in subject for word in subjects):
        return True
    if any(word in sender for word in senders):
        return True

    return False


def _check_subject_keywords(email_data: dict, keywords: list[str]) -> bool:
    subject = email_data.get("subject", "").lower()
    return any(word in subject for word in keywords)


def _check_sender_matches(email_data: dict, senders: list[str]) -> bool:
    sender = email_data.get("from", "").lower()
    return any(word in sender for word in senders)


def classify_email(email_data: dict, rules: dict | None = None) -> str:
    if rules is None:
        rules = {}

    bounce_rules = rules.get("bounce", [])
    ignore_rules = rules.get("ignore", [])
    critical_rules = rules.get("critical", [])
    high_rules = rules.get("high", [])
    client_rules = rules.get("client", [])

    if _check_defaults(email_data, BOUNCE_SUBJECTS, BOUNCE_SENDERS) or _check_rules(email_data, bounce_rules):
        return "bounce"

    if _check_defaults(email_data, IGNORE_SUBJECTS, IGNORE_SENDERS) or _check_rules(email_data, ignore_rules):
        return "ignore"

    if _check_subject_keywords(email_data, CRITICAL_KEYWORDS) or _check_rules(email_data, critical_rules):
        return "critical"

    if _check_sender_matches(email_data, HIGH_SENDERS) or _check_subject_keywords(email_data, HIGH_SUBJECTS) or _check_rules(email_data, high_rules):
        return "high"

    if _check_sender_matches(email_data, CLIENT_SENDERS) or _check_subject_keywords(email_data, CLIENT_SUBJECTS) or _check_rules(email_data, client_rules):
        return "client"

    return "normal"
