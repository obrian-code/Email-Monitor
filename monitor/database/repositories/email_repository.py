import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import func

from monitor.core.database import get_session
from monitor.database.models import Email

logger = logging.getLogger(__name__)


def _apply_filters(q, account_id=None, category=None, search=None, date_from=None, date_to=None):
    if account_id is not None:
        q = q.filter(Email.account_id == account_id)
    if category:
        q = q.filter(Email.category == category)
    if search:
        like = f"%{search}%"
        q = q.filter(
            Email.sender.ilike(like) | Email.subject.ilike(like)
        )
    if date_from:
        q = q.filter(Email.received_at >= date_from)
    if date_to:
        q = q.filter(Email.received_at <= date_to)
    return q


def get_all(limit: int = 100, offset: int = 0, account_id: Optional[int] = None,
            category: Optional[str] = None, search: Optional[str] = None,
            date_from: Optional[str] = None, date_to: Optional[str] = None) -> list[dict]:
    session = get_session()
    try:
        q = _apply_filters(session.query(Email), account_id, category, search, date_from, date_to)
        emails = q.order_by(Email.received_at.desc().nullslast()).limit(limit).offset(offset).all()
        return [e.to_dict() for e in emails]
    except Exception as e:
        logger.error("Error fetching emails: %s", e)
        return []
    finally:
        session.close()


def count(account_id: Optional[int] = None, category: Optional[str] = None,
          search: Optional[str] = None, date_from: Optional[str] = None,
          date_to: Optional[str] = None) -> int:
    session = get_session()
    try:
        q = _apply_filters(session.query(func.count(Email.id)), account_id, category, search, date_from, date_to)
        return q.scalar() or 0
    except Exception as e:
        logger.error("Error counting emails: %s", e)
        return 0
    finally:
        session.close()


def get_by_uid(uid: str, account_id: int) -> Optional[dict]:
    session = get_session()
    try:
        email = session.query(Email).filter(
            Email.uid == uid, Email.account_id == account_id
        ).first()
        return email.to_dict() if email else None
    except Exception as e:
        logger.error("Error fetching email by uid %s: %s", uid, e)
        return None
    finally:
        session.close()


def get_by_id(eid: int) -> Optional[dict]:
    session = get_session()
    try:
        email = session.query(Email).filter(Email.id == eid).first()
        return email.to_dict() if email else None
    except Exception as e:
        logger.error("Error fetching email by id %s: %s", eid, e)
        return None
    finally:
        session.close()


def save(uid: str, account_id: int, sender: str, subject: str,
         category: str = "normal", notified: bool = False,
         received_at: Optional[datetime] = None, body: str = "") -> dict:
    session = get_session()
    try:
        email = Email(
            uid=uid, account_id=account_id, sender=sender,
            subject=subject, body=body, category=category, notified=notified,
            received_at=received_at,
        )
        session.add(email)
        session.commit()
        session.refresh(email)
        return email.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error saving email: %s", e)
        raise
    finally:
        session.close()


def exists(uid: str, account_id: int) -> bool:
    session = get_session()
    try:
        return session.query(Email).filter(
            Email.uid == uid, Email.account_id == account_id
        ).first() is not None
    except Exception as e:
        logger.error("Error checking email existence: %s", e)
        return False
    finally:
        session.close()


def get_daily_counts(days: int = 14) -> list[dict]:
    session = get_session()
    try:
        from sqlalchemy import cast, Date
        rows = (
            session.query(
                cast(Email.received_at, Date).label("day"),
                func.count(Email.id).label("total"),
            )
            .filter(Email.received_at.isnot(None))
            .group_by(cast(Email.received_at, Date))
            .order_by(cast(Email.received_at, Date).desc())
            .limit(days)
            .all()
        )
        rows.reverse()
        return [{"date": str(r.day), "total": r.total} for r in rows]
    except Exception as e:
        logger.error("Error getting daily counts: %s", e)
        return []
    finally:
        session.close()


def get_categories_count() -> dict[str, int]:
    session = get_session()
    try:
        rows = session.query(Email.category, func.count(Email.id)).group_by(Email.category).all()
        return {row[0]: row[1] for row in rows}
    except Exception as e:
        logger.error("Error getting categories count: %s", e)
        return {}
    finally:
        session.close()


def get_today_count() -> int:
    session = get_session()
    try:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        return session.query(Email).filter(Email.received_at >= today).count()
    except Exception as e:
        logger.error("Error getting today count: %s", e)
        return 0
    finally:
        session.close()


def get_top_accounts(limit: int = 10) -> list[dict]:
    session = get_session()
    try:
        rows = (
            session.query(
                Email.account_id,
                func.count(Email.id).label("total"),
                func.max(Email.received_at).label("last_email"),
            )
            .group_by(Email.account_id)
            .order_by(func.count(Email.id).desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "account_id": r.account_id,
                "total": r.total,
                "last_email": r.last_email.isoformat() if r.last_email else None,
            }
            for r in rows
        ]
    except Exception as e:
        logger.error("Error getting top accounts: %s", e)
        return []
    finally:
        session.close()
