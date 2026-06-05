import logging
from typing import Optional

from monitor.core.database import get_session
from monitor.database.models import AuditLog

logger = logging.getLogger(__name__)


def log(user_id: Optional[int], username: str, action: str,
        resource: str = "", resource_id: Optional[int] = None,
        details: str = "", ip_address: str = "") -> dict:
    session = get_session()
    try:
        entry = AuditLog(
            user_id=user_id, username=username, action=action,
            resource=resource, resource_id=resource_id,
            details=details, ip_address=ip_address,
        )
        session.add(entry)
        session.commit()
        session.refresh(entry)
        return entry.to_dict()
    except Exception as e:
        session.rollback()
        logger.error("Error logging audit entry: %s", e)
        raise
    finally:
        session.close()


def get_recent(limit: int = 50) -> list[dict]:
    session = get_session()
    try:
        entries = session.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
        return [e.to_dict() for e in entries]
    except Exception as e:
        logger.error("Error fetching recent audit logs: %s", e)
        return []
    finally:
        session.close()
