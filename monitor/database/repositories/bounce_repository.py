import logging
from typing import Optional

from monitor.core.database import get_session
from monitor.database.models import Bounce

logger = logging.getLogger(__name__)


def _build_query(session, search: Optional[str] = None):
    q = session.query(Bounce)
    if search:
        like = f"%{search}%"
        q = q.filter(
            Bounce.sender.ilike(like)
            | Bounce.recipient.ilike(like)
            | Bounce.subject.ilike(like)
            | Bounce.reason.ilike(like)
        )
    return q


def get_all(limit: int = 100, offset: int = 0, search: Optional[str] = None) -> list[dict]:
    session = get_session()
    try:
        q = _build_query(session, search)
        bounces = q.order_by(Bounce.detected_at.desc()).offset(offset).limit(limit).all()
        return [b.to_dict() for b in bounces]
    except Exception as e:
        logger.error("Error fetching bounces: %s", e)
        return []
    finally:
        session.close()


def count(search: Optional[str] = None) -> int:
    session = get_session()
    try:
        q = _build_query(session, search)
        return q.count()
    except Exception as e:
        logger.error("Error counting bounces: %s", e)
        return 0
    finally:
        session.close()


def save(uid: str, account_id: int, sender: str, recipient: str = "",
         subject: str = "", bounce_type: str = "unknown", reason: str = "") -> dict:
    session = get_session()
    try:
        bounce = Bounce(
            uid=uid, account_id=account_id, sender=sender,
            recipient=recipient, subject=subject,
            bounce_type=bounce_type, reason=reason,
        )
        session.add(bounce)
        session.commit()
        session.refresh(bounce)
        return bounce.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error saving bounce: %s", e)
        raise
    finally:
        session.close()


def count() -> int:
    session = get_session()
    try:
        return session.query(Bounce).count()
    except Exception as e:
        logger.error("Error counting bounces: %s", e)
        return 0
    finally:
        session.close()
